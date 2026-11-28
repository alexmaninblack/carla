/*
 * Copyright (C) 2026 EPAM Systems, Inc.
 * SPDX-License-Identifier: Apache-2.0
 */

#include <memory>

#include <gtest/gtest.h>
#include <core/cm/launcher/instancemanager.hpp>

namespace aos::cm::launcher {

TEST(CMPreinstalledInventoryTest, AcceptsVerifiedComponentAfterInitialSnapshot)
{
    auto manager = std::make_unique<InstanceManager>();
    InstanceStatus baseline;
    baseline.mItemID = "carplay";
    baseline.mSubjectID = "aos-unit-1.0-main";
    baseline.mNodeID = "test-node";
    baseline.mRuntimeID = "test-runtime";
    baseline.mType = UpdateItemTypeEnum::eComponent;
    baseline.mVersion = "0.0.21";
    baseline.mPreinstalled = true;
    baseline.mState = aos::InstanceStateEnum::eFailed;

    ASSERT_TRUE(manager->UpdateStatus(baseline).IsNone());
    EXPECT_TRUE(manager->GetPreinstalledComponents().IsEmpty());

    baseline.mState = aos::InstanceStateEnum::eActive;
    ASSERT_TRUE(manager->UpdateStatus(baseline).IsNone());
    ASSERT_TRUE(manager->UpdateStatus(baseline).IsNone());
    ASSERT_EQ(manager->GetPreinstalledComponents().Size(), 1u);
    EXPECT_EQ(manager->GetPreinstalledComponents()[0], baseline);
}

} // namespace aos::cm::launcher
