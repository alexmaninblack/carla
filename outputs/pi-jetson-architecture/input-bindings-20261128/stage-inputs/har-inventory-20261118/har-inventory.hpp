/*
 * Copyright (C) 2026 EPAM Systems, Inc.
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef SDV_HAR_INVENTORY_RUNTIME_HPP
#define SDV_HAR_INVENTORY_RUNTIME_HPP

#include <memory>

#include <core/common/iamclient/itf/currentnodeinfoprovider.hpp>
#include <core/common/tools/logger.hpp>
#include <core/sm/launcher/itf/instancestatusreceiver.hpp>
#include <core/sm/launcher/itf/runtime.hpp>
#include <sm/launcher/runtimes/config.hpp>
#include <sm/launcher/runtimes/utils/utils.hpp>

namespace aos::sm::launcher {

inline constexpr auto cRuntimeHarInventory = "har-inventory";
inline constexpr auto cHarComponent = "har";
inline constexpr auto cHarPackage = "com.google.display_safety.har";
inline constexpr auto cHarVersion = "1.0.0";

/** Reports the HAR v1 present in the sealed cockpit activation. */
class HarInventoryRuntime final : public RuntimeItf {
public:
    Error Init(const RuntimeConfig& config, iamclient::CurrentNodeInfoProviderItf& provider,
        InstanceStatusReceiverItf& receiver)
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
        return ErrorEnum::eNone;
    }

    Error Start() override
    {
        if (!mVerified) {
            LOG_WRN() << "HAR inventory has no verified baseline";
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
            status = mBaseline;
            return ErrorEnum::eNone;
        }
        return Unsupported();
    }

    Error StopInstance(const InstanceIdent&, InstanceStatus&) override { return Unsupported(); }
    Error Reboot() override { return Unsupported(); }
    Error GetInstanceMonitoringData(const InstanceIdent&, monitoring::InstanceMonitoringData&) override
    {
        return Unsupported();
    }

private:
    static Error Unsupported()
    {
        return Error(ErrorEnum::eNotSupported, "HAR inventory does not perform guest operations");
    }

    RuntimeInfo mRuntimeInfo;
    InstanceStatus mBaseline;
    InstanceStatusReceiverItf* mReceiver {};
    bool mVerified {};
};

} // namespace aos::sm::launcher

#endif
