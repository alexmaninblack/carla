/*
 * Copyright (C) 2026 EPAM Systems, Inc.
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef SDV_CARPLAY_RUNTIME_HPP
#define SDV_CARPLAY_RUNTIME_HPP

#include <cerrno>
#include <chrono>
#include <condition_variable>
#include <memory>
#include <mutex>
#include <spawn.h>
#include <string_view>
#include <sys/wait.h>
#include <thread>

#include <core/common/iamclient/itf/currentnodeinfoprovider.hpp>
#include <core/common/ocispec/itf/ocispec.hpp>
#include <core/sm/imagemanager/itf/iteminfoprovider.hpp>
#include <core/sm/launcher/itf/instancestatusreceiver.hpp>
#include <core/sm/launcher/itf/runtime.hpp>
#include <sm/launcher/runtimes/config.hpp>
#include <sm/launcher/runtimes/utils/utils.hpp>

extern char** environ;

namespace aos::sm::launcher {

inline constexpr auto cRuntimeCarPlay = "carplay";
inline constexpr auto cRuntimeDriverUI = "driverui";
inline constexpr auto cCarPlayBaseline = "0.0.21";
inline constexpr auto cDriverUIBaseline = "0.0.1";
inline constexpr auto cCarPlayLayerMediaType = "application/vnd.aos.image.component.full.v1+gzip";

inline Error RunApkComponentHelper(const char* binary, char* const args[])
{
    pid_t child;
    if (posix_spawn(&child, binary, nullptr, nullptr, args, ::environ) != 0) {
        return Error(ErrorEnum::eRuntime, "cannot start APK delivery coordinator");
    }

    int status;
    pid_t result;
    do {
        result = waitpid(child, &status, 0);
    } while (result < 0 && errno == EINTR);

    if (result != child || !WIFEXITED(status) || WEXITSTATUS(status) != 0) {
        return Error(ErrorEnum::eRuntime, "APK delivery coordinator did not confirm the requested version");
    }

    return ErrorEnum::eNone;
}

struct CarPlayComponent {
    static constexpr auto cRuntime = cRuntimeCarPlay;
    static constexpr auto cBaseline = cCarPlayBaseline;
    static constexpr auto cDelivery = "/usr/libexec/sdv-carplay-delivery";
};

struct DriverUIComponent {
    static constexpr auto cRuntime = cRuntimeDriverUI;
    static constexpr auto cBaseline = cDriverUIBaseline;
    static constexpr auto cDelivery = "/usr/libexec/sdv-driverui-delivery";
};

/** Pass the Service Manager's verified OCI layer to the selected APK coordinator. */
template <typename Component>
Error RunApkComponentDelivery(const char* manifest, const char* digest, const char* layer, const char* version)
{
    const auto* binary = Component::cDelivery;
    char* const args[] = {const_cast<char*>(binary), const_cast<char*>(manifest), const_cast<char*>(digest),
        const_cast<char*>(layer), const_cast<char*>(version), nullptr};

    return RunApkComponentHelper(binary, args);
}

template <typename Component>
bool HasApkComponentBaseline()
{
    const auto* binary = Component::cDelivery;
    char* const args[] = {const_cast<char*>(binary), const_cast<char*>("--report-baseline"), nullptr};

    return RunApkComponentHelper(binary, args).IsNone();
}

inline constexpr auto RunCarPlayDelivery = &RunApkComponentDelivery<CarPlayComponent>;

/** AosEdge component runtime for one admitted Android APK assignment. */
template <typename Component>
class ApkComponentRuntime final : public RuntimeItf {
public:
    using Deliver = decltype(&RunApkComponentDelivery<Component>);
    using BaselineProbe = decltype(&HasApkComponentBaseline<Component>);

    explicit ApkComponentRuntime(
        Deliver deliver = RunApkComponentDelivery<Component>, BaselineProbe baseline = HasApkComponentBaseline<Component>)
        : mDeliver(deliver), mBaselineProbe(baseline)
    {
    }

    ~ApkComponentRuntime() override { static_cast<void>(Stop()); }

    Error Init(const RuntimeConfig& config, iamclient::CurrentNodeInfoProviderItf& provider,
        InstanceStatusReceiverItf& receiver, imagemanager::ItemInfoProviderItf& items, oci::OCISpecItf& ociSpec)
    {
        if (!config.isComponent || config.mType != Component::cRuntime || !config.mConfig) {
            return Error(ErrorEnum::eInvalidArgument, "invalid APK component runtime");
        }
        const auto item = config.mConfig->optValue<std::string>("cloudComponentId", "");
        const auto subject = config.mConfig->optValue<std::string>("cloudSubjectId", "");
        if (!IsUuid(item) || !IsUuid(subject)) {
            return Error(ErrorEnum::eInvalidArgument, "APK component requires an admitted cloud item and subject");
        }

        auto node = std::make_unique<NodeInfo>();
        if (auto err = provider.GetCurrentNodeInfo(*node); !err.IsNone()) {
            return err;
        }
        if (auto err = utils::CreateRuntimeInfo(config.mType, *node, 1, mRuntimeInfo); !err.IsNone()) {
            return err;
        }

        mCloud.mItemID = item.c_str();
        mCloud.mSubjectID = subject.c_str();
        mNodeID = node->mNodeID;
        mCloud.mType = UpdateItemTypeEnum::eComponent;
        mCloud.mInstance = 0;
        mBaseline.mItemID = Component::cRuntime;
        mBaseline.mSubjectID = node->mNodeType;
        mBaseline.mType = UpdateItemTypeEnum::eComponent;
        mBaseline.mInstance = 0;
        mBaseline.mNodeID = node->mNodeID;
        mBaseline.mRuntimeID = mRuntimeInfo.mRuntimeID;
        mBaseline.mVersion = Component::cBaseline;
        mBaseline.mState = InstanceStateEnum::eActive;
        mBaseline.mPreinstalled = true;
        mReceiver = &receiver;
        mItems = &items;
        mOCISpec = &ociSpec;
        return ErrorEnum::eNone;
    }

    Error Start() override
    {
        if (mReporter.joinable()) {
            return ErrorEnum::eNone;
        }

        mStopping = false;
        try {
            mReporter = std::thread([this] { ReportBaseline(); });
        } catch (const std::system_error&) {
            return Error(ErrorEnum::eRuntime, "cannot start APK inventory reporter");
        }

        return ErrorEnum::eNone;
    }

    Error Stop() override
    {
        {
            std::lock_guard<std::mutex> lock(mReportMutex);
            mStopping = true;
        }
        mReportChanged.notify_all();
        if (mReporter.joinable()) {
            mReporter.join();
        }

        return ErrorEnum::eNone;
    }
    Error InitInstances(const Array<InstanceInfo>&) override { return ErrorEnum::eNone; }

    Error GetRuntimeInfo(RuntimeInfo& info) const override
    {
        info = mRuntimeInfo;
        return ErrorEnum::eNone;
    }

    Error StartInstance(const InstanceInfo& instance, InstanceStatus& status) override
    {
        if (instance.mPreinstalled && static_cast<const InstanceIdent&>(instance) == static_cast<const InstanceIdent&>(mBaseline)
            && instance.mRuntimeID == mBaseline.mRuntimeID && instance.mVersion == mBaseline.mVersion
            && instance.mManifestDigest.IsEmpty()) {
            if (!mBaselineProbe()) {
                return Error(ErrorEnum::eRuntime, "APK baseline is not confirmed by Android");
            }

            status = mBaseline;
            return ErrorEnum::eNone;
        }

        if (static_cast<const InstanceIdent&>(instance) != mCloud || instance.mRuntimeID != mRuntimeInfo.mRuntimeID
            || instance.mPreinstalled || instance.mVersion.IsEmpty() || !IsSha256(instance.mManifestDigest.CStr())) {
            return Unsupported();
        }

        StaticString<cFilePathLen> manifestPath;
        if (auto err = mItems->GetBlobPath(instance.mManifestDigest, manifestPath); !err.IsNone()) {
            return err;
        }
        auto manifest = std::make_unique<oci::ImageManifest>();
        if (auto err = mOCISpec->LoadImageManifest(manifestPath, *manifest); !err.IsNone()) {
            return err;
        }
        if (manifest->mLayers.Size() != 1 || manifest->mLayers[0].mMediaType != cCarPlayLayerMediaType
            || !IsSha256(manifest->mLayers[0].mDigest.CStr())) {
            return Error(ErrorEnum::eInvalidArgument, "invalid APK component image layer");
        }

        const auto& layer = manifest->mLayers[0];
        StaticString<cFilePathLen> layerPath;
        if (auto err = mItems->GetBlobPath(layer.mDigest, layerPath); !err.IsNone()) {
            return err;
        }
        if (auto err = mDeliver(instance.mManifestDigest.CStr(), layer.mDigest.CStr() + 7,
                layerPath.CStr(), instance.mVersion.CStr()); !err.IsNone()) {
            return err;
        }

        static_cast<InstanceIdent&>(status) = instance;
        status.mNodeID = mNodeID;
        status.mRuntimeID = mRuntimeInfo.mRuntimeID;
        status.mVersion = instance.mVersion;
        status.mManifestDigest = instance.mManifestDigest;
        status.mState = InstanceStateEnum::eActive;
        status.mError = ErrorEnum::eNone;
        return ErrorEnum::eNone;
    }

    Error StopInstance(const InstanceIdent& instance, InstanceStatus&) override
    {
        // Preserve the installed app while AosEdge resolves its replacement.
        return instance == mCloud || instance == static_cast<const InstanceIdent&>(mBaseline)
            ? Error(ErrorEnum::eNone)
            : Unsupported();
    }

    Error Reboot() override { return Unsupported(); }
    Error GetInstanceMonitoringData(const InstanceIdent&, monitoring::InstanceMonitoringData&) override
    {
        return Unsupported();
    }

private:
    void ReportBaseline()
    {
        constexpr auto pollInterval = std::chrono::seconds(2);
        const auto deadline = std::chrono::steady_clock::now() + std::chrono::minutes(3);
        std::unique_lock<std::mutex> lock(mReportMutex);

        while (!mStopping && std::chrono::steady_clock::now() < deadline) {
            lock.unlock();
            const auto installed = mBaselineProbe();
            lock.lock();
            if (mStopping) {
                break;
            }

            if (installed) {
                lock.unlock();
                if (mReceiver->OnInstancesStatusesReceived(Array<InstanceStatus> {&mBaseline, 1}).IsNone()) {
                    return;
                }
                lock.lock();
            }
            mReportChanged.wait_for(lock, pollInterval, [this] { return mStopping; });
        }
    }

    static bool IsUuid(std::string_view value)
    {
        constexpr auto hex = "0123456789abcdef";
        return value.size() == 36 && value[8] == '-' && value[13] == '-' && value[18] == '-' && value[23] == '-'
            && value.substr(0, 8).find_first_not_of(hex) == std::string_view::npos
            && value.substr(9, 4).find_first_not_of(hex) == std::string_view::npos
            && value.substr(14, 4).find_first_not_of(hex) == std::string_view::npos
            && value.substr(19, 4).find_first_not_of(hex) == std::string_view::npos
            && value.substr(24, 12).find_first_not_of(hex) == std::string_view::npos;
    }

    static bool IsSha256(std::string_view digest)
    {
        return digest.size() == 71 && digest.substr(0, 7) == "sha256:"
            && digest.find_first_not_of("0123456789abcdef", 7) == std::string_view::npos;
    }

    static Error Unsupported()
    {
        return Error(ErrorEnum::eNotSupported, "APK runtime operation is unavailable for this instance");
    }

    RuntimeInfo mRuntimeInfo;
    InstanceIdent mCloud;
    InstanceStatus mBaseline;
    InstanceStatusReceiverItf* mReceiver {};
    decltype(InstanceStatus::mNodeID) mNodeID;
    imagemanager::ItemInfoProviderItf* mItems {};
    oci::OCISpecItf* mOCISpec {};
    Deliver mDeliver;
    BaselineProbe mBaselineProbe;
    std::mutex mReportMutex;
    std::condition_variable mReportChanged;
    std::thread mReporter;
    bool mStopping {};
};

using CarPlayRuntime = ApkComponentRuntime<CarPlayComponent>;
using DriverUIRuntime = ApkComponentRuntime<DriverUIComponent>;

} // namespace aos::sm::launcher

#endif
