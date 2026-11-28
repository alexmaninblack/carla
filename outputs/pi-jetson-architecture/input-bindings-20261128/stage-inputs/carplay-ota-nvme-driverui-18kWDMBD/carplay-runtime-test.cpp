/*
 * Copyright (C) 2026 EPAM Systems, Inc.
 * SPDX-License-Identifier: Apache-2.0
 */

#include <gtest/gtest.h>
#include <core/common/tests/mocks/ocispecmock.hpp>
#include <core/sm/tests/mocks/iteminfoprovidermock.hpp>

#include "../carplay-runtime.hpp"

namespace aos::sm::launcher {
namespace {

constexpr auto cItem = "a805b3ec-e486-4ad3-a5ce-87681acf257e";
constexpr auto cSubject = "f599e21e-e713-4c16-b344-89546363dbcb";

class CarPlayRuntimeTest : public testing::Test,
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
        std::lock_guard<std::mutex> lock(mReportsMutex);
        mReported = statuses[0];
        mReportReady.notify_all();
        return ErrorEnum::eNone;
    }

    RuntimeConfig Config()
    {
        RuntimeConfig config;
        config.mPlugin = cRuntimeCarPlay;
        config.mType = cRuntimeCarPlay;
        config.isComponent = true;
        config.mConfig = new Poco::JSON::Object;
        config.mConfig->set("cloudComponentId", std::string(cItem));
        config.mConfig->set("cloudSubjectId", std::string(cSubject));
        return config;
    }

    std::mutex mReportsMutex;
    std::condition_variable mReportReady;
    InstanceStatus mReported;
    testing::StrictMock<imagemanager::ItemInfoProviderMock> mItems;
    testing::StrictMock<oci::OCISpecMock> mOci;
};

TEST(CarPlayNodeRuntimeCapacity, ReportsEveryPiRuntime)
{
    RuntimeInfoArray runtimes;
    for (const auto* type : {"crun", "rootfs", "vehicle-data-provider", "har", "carplay"}) {
        ASSERT_TRUE(runtimes.EmplaceBack().IsNone()) << type;
        runtimes[runtimes.Size() - 1].mRuntimeType = type;
    }
    EXPECT_EQ(runtimes.Size(), 5u);
}

TEST_F(CarPlayRuntimeTest, ReportsNativeFactoryReceiverAsTheNodeComponent)
{
    CarPlayRuntime runtime(RunCarPlayDelivery, [] { return true; });
    ASSERT_TRUE(runtime.Init(Config(), *this, *this, mItems, mOci).IsNone());
    ASSERT_TRUE(runtime.Start().IsNone());
    {
        std::unique_lock<std::mutex> lock(mReportsMutex);
        ASSERT_TRUE(mReportReady.wait_for(lock, std::chrono::seconds(2),
            [this] { return !mReported.mItemID.IsEmpty(); }));
        EXPECT_STREQ(mReported.mItemID.CStr(), "carplay");
        EXPECT_STREQ(mReported.mSubjectID.CStr(), "aos-unit-1.0-main");
        EXPECT_STREQ(mReported.mVersion.CStr(), "0.0.21");
        EXPECT_TRUE(mReported.mPreinstalled);
        EXPECT_TRUE(mReported.mManifestDigest.IsEmpty());
    }
    EXPECT_TRUE(runtime.Stop().IsNone());
}

TEST_F(CarPlayRuntimeTest, RejectsUnadmittedCloudAssignment)
{
    auto config = Config();
    config.mConfig->remove("cloudSubjectId");
    CarPlayRuntime runtime;
    EXPECT_TRUE(runtime.Init(config, *this, *this, mItems, mOci).Is(ErrorEnum::eInvalidArgument));
}

TEST_F(CarPlayRuntimeTest, ReportsDriverUIOnlyUnderItsOwnRuntime)
{
    auto config = Config();
    DriverUIRuntime runtime(RunApkComponentDelivery<DriverUIComponent>, [] { return true; });
    EXPECT_TRUE(runtime.Init(config, *this, *this, mItems, mOci).Is(ErrorEnum::eInvalidArgument));
    config.mPlugin = cRuntimeDriverUI;
    config.mType = cRuntimeDriverUI;
    ASSERT_TRUE(runtime.Init(config, *this, *this, mItems, mOci).IsNone());
    ASSERT_TRUE(runtime.Start().IsNone());
    std::unique_lock<std::mutex> lock(mReportsMutex);
    ASSERT_TRUE(mReportReady.wait_for(lock, std::chrono::seconds(2),
        [this] { return !mReported.mItemID.IsEmpty(); }));
    EXPECT_STREQ(mReported.mItemID.CStr(), "driverui");
    EXPECT_STREQ(mReported.mVersion.CStr(), "0.0.1");
    EXPECT_TRUE(mReported.mPreinstalled);
}

TEST_F(CarPlayRuntimeTest, ConfirmsOnlyTheAdmittedInstanceAfterNativeActivation)
{
    using testing::_;
    using testing::Invoke;

    const auto manifestDigest = "sha256:" + std::string(64, 'a');
    const auto layerDigest = "sha256:" + std::string(64, 'b');
    CarPlayRuntime runtime([](const char* manifest, const char* digest, const char* path, const char* version) {
        EXPECT_EQ(manifest, "sha256:" + std::string(64, 'a'));
        EXPECT_EQ(digest, std::string(64, 'b'));
        EXPECT_STREQ(version, "2.0.0");
        if (std::string_view(path) == "/verified/failed-layer") {
            return Error(ErrorEnum::eRuntime);
        }
        EXPECT_STREQ(path, "/verified/layer");
        return Error(ErrorEnum::eNone);
    });
    ASSERT_TRUE(runtime.Init(Config(), *this, *this, mItems, mOci).IsNone());
    RuntimeInfo runtimeInfo;
    ASSERT_TRUE(runtime.GetRuntimeInfo(runtimeInfo).IsNone());

    InstanceInfo request;
    request.mItemID = cItem;
    request.mSubjectID = cSubject;
    request.mType = UpdateItemTypeEnum::eComponent;
    request.mInstance = 0;
    request.mPreinstalled = false;
    request.mVersion = "2.0.0";
    request.mManifestDigest = manifestDigest.c_str();
    request.mRuntimeID = "wrong-runtime";
    InstanceStatus status;
    EXPECT_TRUE(runtime.StartInstance(request, status).Is(ErrorEnum::eNotSupported));
    request.mRuntimeID = runtimeInfo.mRuntimeID;
    request.mSubjectID = cItem;
    EXPECT_TRUE(runtime.StartInstance(request, status).Is(ErrorEnum::eNotSupported));
    request.mSubjectID = cSubject;

    EXPECT_CALL(mItems, GetBlobPath(String(manifestDigest.c_str()), _))
        .Times(3).WillRepeatedly(Invoke([](const String&, String& path) { return path.Assign("/verified/manifest"); }));
    EXPECT_CALL(mOci, LoadImageManifest(String("/verified/manifest"), _))
        .WillOnce(Invoke([&layerDigest](const String&, oci::ImageManifest& manifest) {
            return manifest.mLayers.EmplaceBack("application/octet-stream", layerDigest.c_str(), 100);
        }))
        .WillRepeatedly(Invoke([&layerDigest](const String&, oci::ImageManifest& manifest) {
            return manifest.mLayers.EmplaceBack(cCarPlayLayerMediaType, layerDigest.c_str(), 100);
        }));
    EXPECT_CALL(mItems, GetBlobPath(String(layerDigest.c_str()), _))
        .WillOnce(Invoke([](const String&, String& path) { return path.Assign("/verified/failed-layer"); }))
        .WillOnce(Invoke([](const String&, String& path) { return path.Assign("/verified/layer"); }));

    EXPECT_TRUE(runtime.StartInstance(request, status).Is(ErrorEnum::eInvalidArgument));
    EXPECT_TRUE(runtime.StartInstance(request, status).Is(ErrorEnum::eRuntime));
    EXPECT_TRUE(status.mVersion.IsEmpty());
    EXPECT_TRUE(runtime.StartInstance(request, status).IsNone());
    EXPECT_EQ(status.mState, InstanceStateEnum::eActive);
    EXPECT_EQ(status.mVersion, request.mVersion);
    EXPECT_EQ(status.mManifestDigest, request.mManifestDigest);
    EXPECT_EQ(static_cast<const InstanceIdent&>(status), static_cast<const InstanceIdent&>(request));
    EXPECT_TRUE(runtime.StopInstance(status, status).IsNone());
}

} // namespace
} // namespace aos::sm::launcher
