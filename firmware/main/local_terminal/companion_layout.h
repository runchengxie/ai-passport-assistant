#pragma once
namespace CompanionLayout {
inline constexpr int kHeight = 320;
inline constexpr int kSceneY = 48, kSceneHeight = 180;
inline constexpr int kDialogHeight = 70, kDialogBottom = 16;
inline constexpr int kDialogY = kHeight - kDialogHeight - kDialogBottom;
inline constexpr int kMenuHeight = 164, kMenuBottom = 38;
static_assert(kSceneY + kSceneHeight <= kDialogY, "Character and conversation must not overlap");
}  // namespace CompanionLayout
