/*
 * Copyright (C) 2026 EPAM Systems, Inc.
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#include <gtest/gtest.h>
#include <cstdlib>
#include <core/common/tests/mocks/ocispecmock.hpp>
#include <core/sm/tests/mocks/iteminfoprovidermock.hpp>

#include "../har-inventory.hpp"

namespace aos::sm::launcher {
namespace {

// Shape of the admitted v7 desired-state IDs captured from the Pi.
constexpr auto cCloudItem = "a9df1f79-8c3d-4f0f-9007-87e7176fd299";
constexpr auto cCloudSubject = "b9df2e7f-b246-47d8-93d3-cef152065e2f";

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

    RuntimeConfig Config(int code, bool delivery = false)
    {
        RuntimeConfig config;
        config.mPlugin = cRuntimeHarInventory;
        config.mType = cHarComponent;
        config.isComponent = true;
        config.mConfig = new Poco::JSON::Object;
        config.mConfig->set("package", std::string(cHarPackage));
        config.mConfig->set("version", std::string(cHarVersion));
        config.mConfig->set("versionCode", code);
        config.mConfig->set("delivery", delivery);
        if (delivery) {
            config.mConfig->set("cloudComponentId", std::string(cCloudItem));
            config.mConfig->set("cloudSubjectId", std::string(cCloudSubject));
        }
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

TEST_F(HarInventoryTest, NativeAuthenticatedStatusBaseline)
{
    // Opt-in integration case. The scenario supplies a real DomM updater and
    // the fixed root-owned coordinator/adapter in a private mount namespace.
    // No runner replacement, canned status, or update payload is used here.
    if (std::getenv("SDV_HAR_NATIVE_STATUS_PROOF") == nullptr) {
        GTEST_SKIP() << "Requires the isolated OEM mTLS / native DomM scenario";
    }
    testing::StrictMock<imagemanager::ItemInfoProviderMock> items;
    testing::StrictMock<oci::OCISpecMock> ociSpec;
    HarInventoryRuntime runtime;
    ASSERT_TRUE(runtime.Init(Config(1, true), *this, *this, &items, &ociSpec).IsNone());
    ASSERT_TRUE(runtime.Start().IsNone());
    ASSERT_EQ(mReports, 1U);
    EXPECT_STREQ(mReported.mVersion.CStr(), cHarVersion);

    InstanceInfo request;
    static_cast<InstanceIdent&>(request) = mReported;
    request.mRuntimeID = mReported.mRuntimeID;
    request.mVersion = cHarVersion;
    request.mPreinstalled = true;
    InstanceStatus result;
    ASSERT_TRUE(runtime.StartInstance(request, result).IsNone());
    EXPECT_EQ(result, mReported);
}

TEST_F(HarInventoryTest, ReportsDeliveryOnlyAfterCoordinatorConfirmation)
{
    using testing::_;
    using testing::Invoke;

    const auto manifestDigest = "sha256:" + std::string(64, 'a');
    const auto layerDigest = "sha256:" + std::string(64, 'b');
    const auto config = Config(1, true);
    testing::StrictMock<imagemanager::ItemInfoProviderMock> items;
    testing::StrictMock<oci::OCISpecMock> ociSpec;
    HarInventoryRuntime runtime([](const char* action, const char* manifest, const char* digest, const char* path,
                                   const char* version) {
        if (std::string_view(action) == "baseline") {
            return Error(ErrorEnum::eNone);
        }
        EXPECT_STREQ(action, "install");
        EXPECT_EQ(manifest, "sha256:" + std::string(64, 'a'));
        EXPECT_EQ(digest, std::string(64, 'b'));
        EXPECT_STREQ(version, "5.0.0");
        if (std::string_view(path) == "/verified/failed-layer") {
            return Error(ErrorEnum::eRuntime);
        }
        EXPECT_STREQ(path, "/verified/layer");
        return Error(ErrorEnum::eNone);
    });
    ASSERT_TRUE(runtime.Init(config, *this, *this, &items, &ociSpec).IsNone());
    ASSERT_TRUE(runtime.Start().IsNone());

    InstanceInfo request;
    static_cast<InstanceIdent&>(request) = mReported;
    request.mRuntimeID = mReported.mRuntimeID;
    request.mVersion = "5.0.0";
    request.mManifestDigest = manifestDigest.c_str();
    request.mPreinstalled = false;
    InstanceStatus response = mReported;
    EXPECT_TRUE(runtime.StopInstance(mReported, response).IsNone());
    EXPECT_EQ(response, mReported);
    EXPECT_TRUE(runtime.StartInstance(request, response).Is(ErrorEnum::eNotSupported));
    EXPECT_TRUE(runtime.StopInstance(request, response).Is(ErrorEnum::eNotSupported));
    request.mItemID = cCloudItem;
    request.mSubjectID = "c9df2e7f-b246-47d8-93d3-cef152065e2f";
    EXPECT_TRUE(runtime.StartInstance(request, response).Is(ErrorEnum::eNotSupported));
    EXPECT_TRUE(runtime.StopInstance(request, response).Is(ErrorEnum::eNotSupported));
    request.mSubjectID = cCloudSubject;
    request.mItemID = "b9df1f79-8c3d-4f0f-9007-87e7176fd299";
    EXPECT_TRUE(runtime.StartInstance(request, response).Is(ErrorEnum::eNotSupported));
    request.mItemID = cCloudItem;
    request.mRuntimeID = "other-runtime";
    EXPECT_TRUE(runtime.StartInstance(request, response).Is(ErrorEnum::eNotSupported));
    request.mRuntimeID = mReported.mRuntimeID;

    EXPECT_CALL(items, GetBlobPath(String(manifestDigest.c_str()), _))
        .Times(2).WillRepeatedly(Invoke([](const String&, String& path) { return path.Assign("/verified/manifest"); }));
    EXPECT_CALL(ociSpec, LoadImageManifest(String("/verified/manifest"), _))
        .Times(2).WillRepeatedly(Invoke([&layerDigest](const String&, oci::ImageManifest& manifest) {
            return manifest.mLayers.EmplaceBack(cHarLayerMediaType, layerDigest.c_str(), 100);
        }));
    EXPECT_CALL(items, GetBlobPath(String(layerDigest.c_str()), _))
        .WillOnce(Invoke([](const String&, String& path) { return path.Assign("/verified/failed-layer"); }))
        .WillOnce(Invoke([](const String&, String& path) { return path.Assign("/verified/layer"); }));
    EXPECT_TRUE(runtime.StartInstance(request, response).Is(ErrorEnum::eRuntime));
    EXPECT_EQ(response, mReported);
    EXPECT_TRUE(runtime.StartInstance(request, response).IsNone());
    EXPECT_STREQ(response.mVersion.CStr(), "5.0.0");
    EXPECT_EQ(static_cast<const InstanceIdent&>(response), static_cast<const InstanceIdent&>(request));
    EXPECT_EQ(response.mManifestDigest, request.mManifestDigest);
    EXPECT_EQ(response.mState, InstanceStateEnum::eActive);
    EXPECT_FALSE(response.mPreinstalled);
    EXPECT_TRUE(runtime.StopInstance(response, response).IsNone());
}

TEST_F(HarInventoryTest, RejectsDeliveryWithoutBothCloudIdentities)
{
    testing::StrictMock<imagemanager::ItemInfoProviderMock> items;
    testing::StrictMock<oci::OCISpecMock> ociSpec;
    auto config = Config(1, true);
    config.mConfig->remove("cloudComponentId");
    EXPECT_TRUE(mRuntime.Init(config, *this, *this, &items, &ociSpec).Is(ErrorEnum::eInvalidArgument));
}

} // namespace
} // namespace aos::sm::launcher
