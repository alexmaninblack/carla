/*
 * Copyright (C) 2026 EPAM Systems, Inc.
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef SDV_HAR_INVENTORY_RUNTIME_HPP
#define SDV_HAR_INVENTORY_RUNTIME_HPP

#include <cerrno>
#include <memory>
#include <spawn.h>
#include <string_view>
#include <sys/wait.h>

#include <core/common/iamclient/itf/currentnodeinfoprovider.hpp>
#include <core/common/tools/logger.hpp>
#include <core/common/ocispec/itf/ocispec.hpp>
#include <core/sm/imagemanager/itf/iteminfoprovider.hpp>
#include <core/sm/launcher/itf/instancestatusreceiver.hpp>
#include <core/sm/launcher/itf/runtime.hpp>
#include <sm/launcher/runtimes/config.hpp>
#include <sm/launcher/runtimes/utils/utils.hpp>

extern char** environ;

namespace aos::sm::launcher {

inline constexpr auto cRuntimeHarInventory = "har-inventory";
inline constexpr auto cHarComponent = "har";
inline constexpr auto cHarPackage = "com.google.display_safety.har";
inline constexpr auto cHarVersion = "1.0.0";
inline constexpr auto cHarLayerMediaType = "application/vnd.aos.image.component.full.v1+gzip";

/** Invoke the root-owned coordinator without evaluating an artifact path as shell code. */
inline Error RunHarDelivery(
    const char* action, const char* manifest, const char* digest, const char* layer, const char* version)
{
    const char* const binary = "/usr/libexec/sdv-har-delivery";
    char* const args[] = {const_cast<char*>(binary), const_cast<char*>(action), const_cast<char*>(manifest),
        const_cast<char*>(digest), const_cast<char*>(layer), const_cast<char*>(version), nullptr};
    pid_t child;
    if (posix_spawn(&child, binary, nullptr, nullptr, args, ::environ) != 0) {
        return Error(ErrorEnum::eRuntime, "cannot start HAR delivery coordinator");
    }
    int status;
    pid_t result;
    do {
        result = waitpid(child, &status, 0);
    } while (result < 0 && errno == EINTR);
    if (result != child || !WIFEXITED(status) || WEXITSTATUS(status) != 0) {
        return Error(ErrorEnum::eRuntime, "HAR coordinator did not confirm the requested version");
    }
    return ErrorEnum::eNone;
}

/** Reports sealed HAR v1 and optionally delegates verified component delivery. */
class HarInventoryRuntime final : public RuntimeItf {
public:
    using Deliver = decltype(&RunHarDelivery);

    explicit HarInventoryRuntime(Deliver deliver = RunHarDelivery) : mDeliver(deliver) {}

    Error Init(const RuntimeConfig& config, iamclient::CurrentNodeInfoProviderItf& provider,
        InstanceStatusReceiverItf& receiver, imagemanager::ItemInfoProviderItf* items = nullptr,
        oci::OCISpecItf* ociSpec = nullptr)
    {
        if (!config.isComponent || config.mType != cHarComponent) {
            return Error(ErrorEnum::eInvalidArgument, "invalid HAR inventory type");
        }

        auto node = std::make_unique<NodeInfo>();
        if (auto err = provider.GetCurrentNodeInfo(*node); !err.IsNone()) {
            return err;
        }
        if (auto err = utils::CreateRuntimeInfo(config.mType, *node, 1, mRuntimeInfo); !err.IsNone()) {
            return err;
        }

        mReceiver = &receiver;
        mBaseline.mItemID = cHarComponent;
        mBaseline.mSubjectID = node->mNodeType;
        mBaseline.mNodeID = node->mNodeID;
        mBaseline.mRuntimeID = mRuntimeInfo.mRuntimeID;
        mBaseline.mType = UpdateItemTypeEnum::eComponent;
        mBaseline.mInstance = 0;
        mBaseline.mPreinstalled = true;
        mBaseline.mVersion = cHarVersion;
        mBaseline.mState = InstanceStateEnum::eActive;

        // The stage verifier binds this manifest to the retained guest disk.
        mVerified = config.mConfig && config.mConfig->optValue<std::string>("package", "") == cHarPackage
            && config.mConfig->optValue<std::string>("version", "") == cHarVersion
            && config.mConfig->optValue<int>("versionCode", 0) == 1;
        mDeliveryEnabled = mVerified && items && ociSpec && config.mConfig->optValue<bool>("delivery", false);
        if (mDeliveryEnabled) {
            const auto item = config.mConfig->optValue<std::string>("cloudComponentId", "");
            const auto subject = config.mConfig->optValue<std::string>("cloudSubjectId", "");
            if (!IsUuid(item) || !IsUuid(subject)) {
                return Error(ErrorEnum::eInvalidArgument, "HAR delivery requires an admitted cloud item and subject");
            }
            mCloud = mBaseline;
            mCloud.mItemID = item.c_str();
            mCloud.mSubjectID = subject.c_str();
            mCloud.mPreinstalled = false;
        }
        mItems = items;
        mOCISpec = ociSpec;
        return ErrorEnum::eNone;
    }

    Error Start() override
    {
        if (!mVerified) {
            LOG_WRN() << "HAR inventory has no verified baseline";
            return ErrorEnum::eNone;
        }
        if (mDeliveryEnabled && !mDeliver("baseline", nullptr, nullptr, nullptr, nullptr).IsNone()) {
            LOG_INF() << "HAR v1 is not the healthy native boot";
            return ErrorEnum::eNone;
        }
        return mReceiver->OnInstancesStatusesReceived(Array<InstanceStatus> {&mBaseline, 1});
    }

    Error Stop() override { return ErrorEnum::eNone; }
    Error InitInstances(const Array<InstanceInfo>&) override { return ErrorEnum::eNone; }

    Error GetRuntimeInfo(RuntimeInfo& info) const override
    {
        info = mRuntimeInfo;
        return ErrorEnum::eNone;
    }

    Error StartInstance(const InstanceInfo& instance, InstanceStatus& status) override
    {
        if (mVerified && instance.mPreinstalled && instance.mManifestDigest.IsEmpty()
            && static_cast<const InstanceIdent&>(mBaseline) == static_cast<const InstanceIdent&>(instance)
            && instance.mRuntimeID == mBaseline.mRuntimeID && instance.mVersion == mBaseline.mVersion) {
            if (mDeliveryEnabled) {
                if (auto err = mDeliver("baseline", nullptr, nullptr, nullptr, nullptr); !err.IsNone()) {
                    return err;
                }
            }
            status = mBaseline;
            return ErrorEnum::eNone;
        }
        if (!mDeliveryEnabled || static_cast<const InstanceIdent&>(instance) != mCloud
            || instance.mRuntimeID != mBaseline.mRuntimeID
            || instance.mPreinstalled
            || instance.mVersion.IsEmpty() || !IsSha256(instance.mManifestDigest.CStr())) {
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
        if (manifest->mLayers.Size() != 1 || manifest->mLayers[0].mMediaType != cHarLayerMediaType
            || !IsSha256(manifest->mLayers[0].mDigest.CStr())) {
            return Error(ErrorEnum::eInvalidArgument, "invalid HAR image layer");
        }
        const auto& layer = manifest->mLayers[0];
        StaticString<cFilePathLen> layerPath;
        if (auto err = mItems->GetBlobPath(layer.mDigest, layerPath); !err.IsNone()) {
            return err;
        }
        if (auto err = mDeliver("install", instance.mManifestDigest.CStr(), layer.mDigest.CStr() + 7,
                layerPath.CStr(), instance.mVersion.CStr()); !err.IsNone()) {
            return err;
        }
        status = mBaseline;
        static_cast<InstanceIdent&>(status) = instance;
        status.mVersion = instance.mVersion;
        status.mManifestDigest = instance.mManifestDigest;
        status.mState = InstanceStateEnum::eActive;
        status.mError = ErrorEnum::eNone;
        return ErrorEnum::eNone;
    }

    Error StopInstance(const InstanceIdent& instance, InstanceStatus&) override
    {
        // The launcher stops the old record before resolving the replacement.
        // Keep the installed HAR running until the native activation.
        return mDeliveryEnabled && (instance == static_cast<const InstanceIdent&>(mBaseline) || instance == mCloud)
            ? Error(ErrorEnum::eNone) : Unsupported();
    }
    Error Reboot() override { return Unsupported(); }
    Error GetInstanceMonitoringData(const InstanceIdent&, monitoring::InstanceMonitoringData&) override
    {
        return Unsupported();
    }

private:
    static bool IsUuid(std::string_view value)
    {
        if (value.size() != 36) {
            return false;
        }
        for (size_t index = 0; index < value.size(); ++index) {
            const bool separator = index == 8 || index == 13 || index == 18 || index == 23;
            if (separator ? value[index] != '-' : std::string_view("0123456789abcdef").find(value[index])
                    == std::string_view::npos) {
                return false;
            }
        }
        return true;
    }

    static bool IsSha256(std::string_view digest)
    {
        return digest.size() == 71 && digest.substr(0, 7) == "sha256:"
            && digest.find_first_not_of("0123456789abcdef", 7) == std::string_view::npos;
    }

    static Error Unsupported()
    {
        return Error(ErrorEnum::eNotSupported, "HAR runtime operation is unavailable for this instance");
    }

    RuntimeInfo mRuntimeInfo;
    InstanceStatus mBaseline;
    InstanceIdent mCloud;
    InstanceStatusReceiverItf* mReceiver {};
    imagemanager::ItemInfoProviderItf* mItems {};
    oci::OCISpecItf* mOCISpec {};
    Deliver mDeliver;
    bool mVerified {};
    bool mDeliveryEnabled {};
};

} // namespace aos::sm::launcher

#endif
