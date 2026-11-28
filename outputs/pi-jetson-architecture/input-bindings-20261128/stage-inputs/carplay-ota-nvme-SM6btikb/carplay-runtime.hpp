/*
 * Copyright (C) 2026 EPAM Systems, Inc.
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef SDV_CARPLAY_RUNTIME_HPP
#define SDV_CARPLAY_RUNTIME_HPP

#include <cerrno>
#include <memory>
#include <spawn.h>
#include <string_view>
#include <sys/wait.h>

#include <core/common/iamclient/itf/currentnodeinfoprovider.hpp>
#include <core/common/ocispec/itf/ocispec.hpp>
#include <core/sm/imagemanager/itf/iteminfoprovider.hpp>
#include <core/sm/launcher/itf/runtime.hpp>
#include <sm/launcher/runtimes/config.hpp>
#include <sm/launcher/runtimes/utils/utils.hpp>

extern char** environ;

namespace aos::sm::launcher {

inline constexpr auto cRuntimeCarPlay = "carplay";
inline constexpr auto cCarPlayLayerMediaType = "application/vnd.aos.image.component.full.v1+gzip";

/** Pass the Service Manager's verified OCI layer to the CarPlay coordinator. */
inline Error RunCarPlayDelivery(const char* manifest, const char* digest, const char* layer, const char* version)
{
    const char* const binary = "/usr/libexec/sdv-carplay-delivery";
    char* const args[] = {const_cast<char*>(binary), const_cast<char*>(manifest), const_cast<char*>(digest),
        const_cast<char*>(layer), const_cast<char*>(version), nullptr};

    pid_t child;
    if (posix_spawn(&child, binary, nullptr, nullptr, args, ::environ) != 0) {
        return Error(ErrorEnum::eRuntime, "cannot start CarPlay delivery coordinator");
    }

    int status;
    pid_t result;
    do {
        result = waitpid(child, &status, 0);
    } while (result < 0 && errno == EINTR);

    if (result != child || !WIFEXITED(status) || WEXITSTATUS(status) != 0) {
        return Error(ErrorEnum::eRuntime, "CarPlay coordinator did not confirm the requested version");
    }

    return ErrorEnum::eNone;
}

/** AosEdge component runtime for a single admitted CarPlay receiver assignment. */
class CarPlayRuntime final : public RuntimeItf {
public:
    using Deliver = decltype(&RunCarPlayDelivery);

    explicit CarPlayRuntime(Deliver deliver = RunCarPlayDelivery) : mDeliver(deliver) {}

    Error Init(const RuntimeConfig& config, iamclient::CurrentNodeInfoProviderItf& provider,
        imagemanager::ItemInfoProviderItf& items, oci::OCISpecItf& ociSpec)
    {
        if (!config.isComponent || config.mType != cRuntimeCarPlay || !config.mConfig) {
            return Error(ErrorEnum::eInvalidArgument, "invalid CarPlay component runtime");
        }
        const auto item = config.mConfig->optValue<std::string>("cloudComponentId", "");
        const auto subject = config.mConfig->optValue<std::string>("cloudSubjectId", "");
        if (!IsUuid(item) || !IsUuid(subject)) {
            return Error(ErrorEnum::eInvalidArgument, "CarPlay requires an admitted cloud item and subject");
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
        mItems = &items;
        mOCISpec = &ociSpec;
        return ErrorEnum::eNone;
    }

    Error Start() override { return ErrorEnum::eNone; }
    Error Stop() override { return ErrorEnum::eNone; }
    Error InitInstances(const Array<InstanceInfo>&) override { return ErrorEnum::eNone; }

    Error GetRuntimeInfo(RuntimeInfo& info) const override
    {
        info = mRuntimeInfo;
        return ErrorEnum::eNone;
    }

    Error StartInstance(const InstanceInfo& instance, InstanceStatus& status) override
    {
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
            return Error(ErrorEnum::eInvalidArgument, "invalid CarPlay image layer");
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
        // Preserve the installed receiver while AosEdge resolves its replacement.
        return instance == mCloud ? Error(ErrorEnum::eNone) : Unsupported();
    }

    Error Reboot() override { return Unsupported(); }
    Error GetInstanceMonitoringData(const InstanceIdent&, monitoring::InstanceMonitoringData&) override
    {
        return Unsupported();
    }

private:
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
        return Error(ErrorEnum::eNotSupported, "CarPlay runtime operation is unavailable for this instance");
    }

    RuntimeInfo mRuntimeInfo;
    InstanceIdent mCloud;
    decltype(InstanceStatus::mNodeID) mNodeID;
    imagemanager::ItemInfoProviderItf* mItems {};
    oci::OCISpecItf* mOCISpec {};
    Deliver mDeliver;
};

} // namespace aos::sm::launcher

#endif
