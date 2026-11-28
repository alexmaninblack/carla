/*
 * Copyright (C) 2026 EPAM Systems, Inc.
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#include <gtest/gtest.h>

#include "../har-inventory.hpp"

namespace aos::sm::launcher {
namespace {

class HarInventoryTest : public testing::Test,
                         public iamclient::CurrentNodeInfoProviderItf,
                         public InstanceStatusReceiverItf {
protected:
    Error GetCurrentNodeInfo(NodeInfo& node) const override
    {
        node.mNodeID = "test-pi";
        node.mNodeType = "aos-unit-1.0-main";
        return node.mCPUs.EmplaceBack();
    }

    Error SubscribeListener(iamclient::CurrentNodeInfoListenerItf&) override { return ErrorEnum::eNotSupported; }
    Error UnsubscribeListener(iamclient::CurrentNodeInfoListenerItf&) override { return ErrorEnum::eNotSupported; }
    Error RebootRequired(const String&) override { return ErrorEnum::eNotSupported; }

    Error OnInstancesStatusesReceived(const Array<InstanceStatus>& statuses) override
    {
        mReported = statuses[0];
        ++mReports;
        return ErrorEnum::eNone;
    }

    RuntimeConfig Config(int code)
    {
        RuntimeConfig config;
        config.mPlugin = cRuntimeHarInventory;
        config.mType = cHarComponent;
        config.isComponent = true;
        config.mConfig = new Poco::JSON::Object;
        config.mConfig->set("package", std::string(cHarPackage));
        config.mConfig->set("version", std::string(cHarVersion));
        config.mConfig->set("versionCode", code);
        return config;
    }

    HarInventoryRuntime mRuntime;
    InstanceStatus mReported;
    size_t mReports {};
};

TEST_F(HarInventoryTest, ReportsVerifiedBaselineAndRejectsMutations)
{
    ASSERT_TRUE(mRuntime.Init(Config(1), *this, *this).IsNone());
    ASSERT_TRUE(mRuntime.Start().IsNone());
    ASSERT_EQ(mReports, 1U);
    EXPECT_STREQ(mReported.mItemID.CStr(), cHarComponent);
    EXPECT_STREQ(mReported.mVersion.CStr(), cHarVersion);
    EXPECT_STREQ(mReported.mSubjectID.CStr(), "aos-unit-1.0-main");
    EXPECT_STREQ(mReported.mNodeID.CStr(), "test-pi");
    EXPECT_TRUE(mReported.mPreinstalled);
    EXPECT_EQ(mReported.mState, InstanceStateEnum::eActive);

    InstanceInfo request;
    static_cast<InstanceIdent&>(request) = mReported;
    request.mRuntimeID = mReported.mRuntimeID;
    request.mVersion = cHarVersion;
    InstanceStatus response;
    EXPECT_TRUE(mRuntime.StartInstance(request, response).IsNone());
    EXPECT_EQ(response, mReported);

    request.mVersion = "2.0.0";
    EXPECT_TRUE(mRuntime.StartInstance(request, response).Is(ErrorEnum::eNotSupported));
    request.mVersion = cHarVersion;
    request.mManifestDigest = "sha256:artifact";
    EXPECT_TRUE(mRuntime.StartInstance(request, response).Is(ErrorEnum::eNotSupported));
    EXPECT_TRUE(mRuntime.StopInstance(request, response).Is(ErrorEnum::eNotSupported));
    EXPECT_TRUE(mRuntime.Reboot().Is(ErrorEnum::eNotSupported));
    EXPECT_EQ(mReports, 1U);
}

TEST_F(HarInventoryTest, WithholdsUnverifiedBaseline)
{
    auto config = Config(2);
    ASSERT_TRUE(mRuntime.Init(config, *this, *this).IsNone());
    EXPECT_TRUE(mRuntime.Start().IsNone());
    EXPECT_EQ(mReports, 0U);
    config.mConfig = nullptr;
    ASSERT_TRUE(mRuntime.Init(config, *this, *this).IsNone());
    EXPECT_TRUE(mRuntime.Start().IsNone());
    EXPECT_EQ(mReports, 0U);
}

} // namespace
} // namespace aos::sm::launcher
