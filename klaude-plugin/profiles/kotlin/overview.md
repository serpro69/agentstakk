# Kotlin profile

## What this profile covers

Idiomatic Kotlin source code: null safety, coroutines and structured concurrency, data classes and sealed hierarchies, extension functions, scope functions, interop boundaries with Java, build scripts (`.kts`), and SOLID principles expressed in Kotlin terms.

## When it activates

Any file with a `.kt` or `.kts` extension in scope. See [DETECTION.md](DETECTION.md) for the authoritative rule. Activation is additive with other profiles on the same diff.

## Populated phases

- [Implementation](implement/index.md) — `/kk:implement` loads Kotlin idioms, failure handling and resource ownership for new and existing files. It combines applicable JVM interoperability, coroutine, Android lifecycle and Multiplatform source-set guidance. A Gradle repository URL edit uses only the core.
- [Testing](test/index.md) — `/kk:test` selects the owning suite, checks prerequisites and distinguishes executed tests from reused results. It adds guidance for deterministic coroutine tests, Android host and device checks, and Multiplatform coverage by target.
- `review-code/` — checklists consumed by `/kk:review-code` (security, SOLID, code-quality, removal-plan).

## Looking up Kotlin dependencies

When adding or upgrading a dependency, follow the `/kk:dependency-handling` skill's cascade:

1. **capy-first** — query the project's indexed `kk:lang-idioms` / `kk:project-conventions` / prior context7 fetches.
2. **context7** — fetch current docs for the library or framework (Ktor, kotlinx.coroutines, Exposed, Arrow, etc.).
3. **web** — fall back to [Maven Central](https://search.maven.org), [Kotlin docs](https://kotlinlang.org/docs), or the project's own repository README only if the first two yield nothing.

Project dependency metadata lives in `build.gradle.kts` (preferred), `build.gradle`, or `pom.xml` with a lockfile for resolved versions. Version-specific behaviors must be verified against the version the build resolves to, not the latest available.
