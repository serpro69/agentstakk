# Kotlin test guidance

When an in-scope `.kt` or `.kts` path activates Kotlin, `$kk:test` loads both core guides and all matching conditional guides before investigating source, interpreting reports, writing tests or running checks. Only the bounded routing below may inspect content earlier.

## Always load

- [testing.md](testing.md) — Choose behavioral checks, cover Java boundaries and isolate test state.
- [validators.md](validators.md) — Resolve the project and suite, check prerequisites and report execution evidence.

## Conditional

- [coroutines.md](coroutines.md) — Virtual time, scheduler ownership, cancellation and Flow cleanup. **Load if:** the task explicitly concerns coroutines or Kotlin Flow, or affected or planned code contains a `suspend` declaration or a `suspend` function type, imports from `kotlinx.coroutines` or its subpackages (including aliases, Flow and test APIs), or uses a fully qualified name from those packages. The word “flow” alone is insufficient.

- [android.md](android.md) — Host and device suites, variant wiring and lifecycle coverage. **Load if:** the task explicitly concerns Android, affected or planned code imports or uses a qualified name under `android.*`, or the target belongs to `androidMain`, `androidTest`, `androidUnitTest`, `androidInstrumentedTest`, `androidHostTest`, `androidDeviceTest` or `androidAndroidTest`. For an ambiguous root, also load when the bounded lookup below maps it to an Android source set (including a custom flavor), or when no specific mapping resolves the question and an Android application or library plugin applies. A shared AndroidX dependency alone is insufficient.

- [multiplatform.md](multiplatform.md) — Participating compilations, target test tasks and coverage gaps. **Load if:** any of the following applies.
  - The task explicitly concerns Kotlin Multiplatform (KMP), including changes to target wiring, or affected or planned code contains an `expect` or `actual` declaration.
  - The target is in a KMP source set, including an identified intermediate set. Paths such as `commonMain`, `commonTest`, `jvmMain`, `jvmTest`, `iosMain`, `iosTest` and `androidMain` qualify even for a planned file.
  - The source set is `androidUnitTest`, `androidInstrumentedTest`, `androidHostTest`, `androidDeviceTest` or `androidAndroidTest`. These select both Android and KMP.
  - For an ambiguous root, the bounded lookup below maps the source to KMP or, without a specific mapping, shows an applied Multiplatform plugin. For `androidTest`, also load KMP if the lookup cannot distinguish a legacy KMP layout from standard Android. A confirmed standard Android `androidTest` adds only Android unless another KMP signal applies.

### Routing before investigation

- Resolve each condition independently for the affected Kotlin paths, already identified tests of the changed behavior and planned test constructs. Combine matches across files. A Flow collector in `androidMain` selects all three guides. An iOS-only edit gains no Android guidance from another target in the same module.
- Start with known task facts and source-set paths. Count real code, including enclosing declarations. Ignore comments, example strings, bare type names, unrelated files and mere dependency availability. For `*.gradle.kts`, evaluate the build behavior being changed. Other `.kts` scripts can contain ordinary Kotlin behavior.
- Prefer a specific mapping over module-wide targets. Only for an open platform question (such as `src/main/kotlin`, a custom root or conflicting signals), inspect the candidate module's `build.gradle.kts`, `build.gradle` or `pom.xml` for applied plugins, target declarations or source-root mappings. Treat proximity as provisional. Ignore siblings and `apply false`. When both Android and KMP plugins apply and Android membership remains unclear, load both guides.
- Log the path and predicate for each inspection. Stay within about 16 KiB total per candidate file. Do not run builds, trace symbols, search for tests or follow the build graph during routing. Load affected guides conservatively if aliases, remappings, convention plugins or truncation prevent a decision. A standalone file without platform clues gets the core and any matching code guidance.

After loading, confirm ownership, versions and actual test wiring. If investigation reveals another applicable guide, load it before the affected work.
