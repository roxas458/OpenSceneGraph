# Fork 0.3.0 — Graphics Context Recovery & GPU Resource Management

Development branch based on 0.2.0. Upstream version and license are unchanged.

## Native changes
- iOS: check drawable storage and both drawable/MSAA framebuffer completeness; destroy partial allocations, clear the default FBO, leave recovery pending and skip queued rendering operations when creation fails. Ignore transient nonpositive resize dimensions. Allocate storage on the EAGL-owning thread.
- Texture pool: subtract active and orphaned counts separately on context discard. Pending orphans are still counted active. The caller must quiesce rendering and producers before discarding; the mutex alone is not a full concurrency guarantee.
- Android: use the NDK toolchain search paths and select the highest requested GLES library. GLES3 sample requests context preservation on pause and gates drawing on positive surface dimensions. Preservation is best effort; the sample still recreates its viewer on surface changes and does not preserve the scene after context loss.

## Manual experimental library build recipes

These are unverified configuration recipes, not completed APK/IPA builds. Use a fresh build directory per target. Install the Android NDK, CMake and Ninja first; set ANDROID_NDK_HOME to the actual NDK directory. On macOS select the installed Xcode and choose a supported deployment target. Third-party plugins are disabled for the first core compilation; additional dependencies may be needed.

Android (ARM64, GLES3):

```sh
cmake -S . -B build/android-arm64 -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 \
  -DOPENGL_PROFILE=GLES3 -DOSG_FIND_3RD_PARTY_DEPS=OFF \
  -DBUILD_OSG_APPLICATIONS=OFF -DBUILD_OSG_EXAMPLES=OFF -DBUILD_OSG_PLUGINS=OFF
cmake --build build/android-arm64 --target osg osgViewer
```

iOS (device ARM64, GLES3, macOS only):

```sh
cmake -S . -B build/ios-arm64 -G Xcode \
  -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT=iphoneos \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0 \
  -DOSG_BUILD_PLATFORM_IPHONE=ON -DIPHONE_VERSION_MIN=15.0 \
  -DOPENGL_PROFILE=GLES3 -DDYNAMIC_OPENSCENEGRAPH=OFF \
  -DDYNAMIC_OPENTHREADS=OFF -DBUILD_OSG_APPLICATIONS=OFF \
  -DBUILD_OSG_EXAMPLES=OFF -DBUILD_OSG_PLUGINS=OFF
cmake --build build/ios-arm64 --config Release --target osg osgViewer
```

## Validation and known limits

Run `python3 tests/mobile_regression.py` and `python3 tests/texture_discard_regression.py` with CMake and a C++ compiler. These are isolated source-level harnesses, not GPU tests. Verify framebuffer failures, repeated resize, background/foreground transitions and true context loss on real devices. The iOS resize flag and UIKit/GL thread ownership require further synchronization review; do not assume full multithreaded safety. Verify plugin ABI and GL4ES integration before changing OpenMW-Mobile's pinned OSG dependency. No automatic workflow, full platform compile, artifact or device test is claimed.
