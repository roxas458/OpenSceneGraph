# Fork 0.4.0 — Advanced Texture Streaming & Mobile Rendering Optimization

Development snapshot, not an upstream release. Original licensing and version macros are preserved.

## Changes
- Evict only the necessary orphaned textures; keep remaining objects available for reuse. Before new allocation in a bounded pool, attempt to reclaim orphaned objects from other profiles. The budget remains advisory if active allocations cannot be reclaimed.
- Use subtraction for overflow-safe budget checks; estimate mip dimensions per level, clamp ASTC dimensions to one, and prevent individual profile size overflow. Accounting remains an estimate, not exact driver memory telemetry. Total pool counters are still 32-bit.
- Use the existing floor-based mip level helper for non-power-of-two 2D textures. Avoid claiming mip levels for framebuffer copies when hardware mip generation is unavailable.
- Recheck pending orphans under the existing mutex before reusing an active object. This is not a full thread-safety guarantee.
- iOS: consume resize requests atomically before framebuffer allocation and retain failed recovery requests; propagate EAGL unbind failure. UIKit and camera/state access still require synchronization review.
- Android GLES3 example: distinguish a newly created EGL context from a resize; use JNI to resize the existing graphics context rather than replacing the viewer on every resize. True EGL loss still rebuilds the example viewer and does not preserve the scene. Correct a GLSL reference to the OSG model-view uniform.

## Validation
Run the prior isolated regression scripts plus `python3 tests/texture_pool_regression.py`. The latter compiles extracted budget and eviction methods using mocks and checks non-power-of-two mip levels. These are not GPU tests. Verify actual Android and iOS compilation, pause/resume, context loss and resource counts on hardware. No mobile builds or FPS improvements are claimed.

## OpenMW-Mobile
Keep the pinned dependency until the OpenMW-Mobile Android shader patch chain, GL4ES iOS compatibility, plugin ABI and native dependency builds are validated. The Android GLES3 sample is not the OpenMW runtime. No changes were made to OpenMW-Mobile in this release.

No automatic workflows enabled.
