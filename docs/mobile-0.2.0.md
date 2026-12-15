# Fork 0.2.0 — Modern Mobile Compatibility & Rendering Stability

Development snapshot; upstream version and licensing remain unchanged.

## Changes

- Retain the TXP error-string reset fix from 0.1.0.
- Resolve the active iOS device SDK via xcrun, preserving an explicit IPHONE_SDKROOT or version selection. The legacy iOS configuration is still experimental; pass the supported deployment target explicitly.
- Define both GLES2 and GLES3 profile options independently on fresh CMake configurations. Reconfigure in a fresh directory when changing profiles.
- Correct Android legacy Android.mk GLES3 library selection (including combined GLES2/GLES3). Native NDK CMake linking and packaging are not validated by this change.
- Only record a successful makeCurrent; do not swap/clear after a failed bind in the fallback path.
- Return native EAGL bind failure, use GL_NEAREST for multisample color resolves, release replaced touch maps and detach the view before removing it from its superview.

## OpenMW-Mobile compatibility review

OpenMW-Mobile 0.5.2 uses a staged Android engine and shader patch chain; on iOS its experimental GL4ES static desktop-GL compatibility layer runs through SDL/EAGL. Raw GLES is not equivalent to that desktop GL interface. Do not change the pinned dependency or enable the native OSG iOS viewer in OpenMW-Mobile without a separate integration build. This fork is based on upstream OSG 3.7.0 development sources; ABI and plugin compatibility are not established.

## Validation gates

Use a clean CMake build directory and explicit OpenGL profile for each platform. Check Android ARM64 NDK compilation/linking, GLES2/GLES3 shader rendering and pause/resume, then iOS ARM64 Xcode build, EAGL context failure, multisample resolve and view teardown. Check desktop builds, OSG plugin loading and OpenMW integration separately. No mobile SDK compile or physical device test is claimed.
