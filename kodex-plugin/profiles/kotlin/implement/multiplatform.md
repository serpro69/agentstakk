# Kotlin Multiplatform source sets

## Find the consumers

Confirm the owning module and the [compilations](https://kotlinlang.org/docs/multiplatform/multiplatform-configure-compilations.html) that include the edited or planned file. Check target declarations, custom roots and the [source-set hierarchy](https://kotlinlang.org/docs/multiplatform/multiplatform-advanced-project-structure.html). If `iosArm64Main` depends on `iosMain`, it can use declarations from `iosMain`. Code in `iosMain` must also work for its other consumers and cannot assume access to `iosArm64Main`.

## Keep shared code portable

- For a new file, choose the source set shared by the intended consumers. Check imports, helper implementations, public types and dependency variants against **every** participating target. A library can expose different APIs on different platforms. Keep test-only dependencies out of production code.
- Prefer an existing [common API](https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html). For example, a helper in `jvmMain` is unavailable to `commonMain` even if both files declare the same package. Keep platform calls behind the project's existing boundary in the appropriate platform or intermediate set.
- When changing an [`expect`/`actual` contract](https://kotlinlang.org/docs/multiplatform/multiplatform-expect-actual.html), trace both directions. Preserve matching packages, signatures and behavior. Check that each affected platform target receives a matching implementation. One `actual` in `iosMain` can serve both device and simulator targets.

Use the project's compilation and behavioral checks for the participating targets. Report which targets were checked and which remain unverified, including any missing host or toolchain.
