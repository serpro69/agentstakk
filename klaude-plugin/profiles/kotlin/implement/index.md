# Kotlin implementation

After Kotlin activates, resolve guidance for each affected or planned `.kt` or `.kts` path and combine the matches. Load all selected files before the `/kk:implement` checkpoint.

## Always load

- [idioms.md](idioms.md) — Module conventions, scripts, nullability, data ownership and public APIs.
- [errors-and-resources.md](errors-and-resources.md) — Expected outcomes, failure propagation and resource lifetimes.

## Conditional

- [jvm.md](jvm.md) — Java boundaries, callable signatures and JVM compatibility. **Load if:** any of the following applies.
  - The task explicitly involves Java interoperability or JVM compatibility, or the target is in `jvmMain` or `jvmTest`.
  - The task identifies a relevant Java caller or declaration. If investigation after the checkpoint first reveals that the affected Kotlin calls Java or has a Java caller, load this guide before editing.
  - Affected or planned code imports or uses a qualified name under `java.*` or `javax.*`, or uses a JVM annotation such as `@JvmName`.

  For `*.gradle.kts`, apply these tests only to the build behavior being changed. Changing the JVM target qualifies. Changing only a repository URL stays core-only even if an unchanged Java API constructs the URI.

- [coroutines.md](coroutines.md) — Structured failure, cancellation, dispatchers and Flow lifetimes. **Load if:** the task explicitly concerns coroutines or Kotlin Flow, or affected or planned code contains a `suspend` declaration or a `suspend` function type, imports from `kotlinx.coroutines` or its subpackages (including aliases, Flow and test APIs), or uses a fully qualified name from those packages. The word “flow” alone is insufficient.

- [android.md](android.md) — Lifecycle owners, UI state, context retention and main-thread safety. **Load if:** the task explicitly concerns Android, affected or planned code imports or uses a qualified name under `android.*`, or the target belongs to `androidMain`, `androidTest`, `androidUnitTest`, `androidInstrumentedTest`, `androidHostTest`, `androidDeviceTest` or `androidAndroidTest`. Also load for an ambiguous source root when the bounded lookup below finds an applied Android application or library plugin and no more specific mapping resolves the question. A shared AndroidX dependency alone is insufficient.

### Routing before the checkpoint

- Evaluate each condition independently. An Android view collecting a Kotlin Flow needs both guides. A confirmed iOS-only source set gains no Android guidance from another target in the same module.
- Start with known task facts, planned constructs and affected paths. Count real code, including enclosing declarations. Ignore comments, example strings, bare type names, unrelated files and the mere availability of dependencies. A new file can qualify from its path or planned code.
- For `*.gradle.kts`, evaluate every condition against the build behavior being changed. A nearby plugin declaration alone adds no guides. Evaluate other `.kts` scripts for actual Kotlin behavior.
- Prefer a specific source-set mapping over the module's other targets. Only for an open platform question (such as an ambiguous `src/main/kotlin`, custom root or conflicting signals), inspect the candidate module's `build.gradle.kts`, `build.gradle` or `pom.xml` for applied plugins, declared targets or source-root mappings. Treat proximity as provisional. Ignore siblings and `apply false`. A JVM plugin can settle platform scope but cannot by itself select the JVM guide.
- Log the path and predicate for each inspection. Stay within about 16 KiB total per candidate file. Do not run builds, trace symbols, search for tests or follow the build graph during routing. If an alias, remapping, convention plugin or truncation leaves a condition undecidable, load the affected guide conservatively. A standalone file without platform clues gets the core and any matching code guidance.

After the checkpoint, confirm ownership, source sets and versions from project instructions, settings, effective build configuration and test wiring. Check aliases, conventions and included builds where relevant. Load newly applicable guidance before the affected edit. If ownership stays unclear, state the missing evidence and avoid assuming a platform.
