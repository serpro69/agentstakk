# Kotlin idioms and contracts

## Fit the owning module

Follow the module's language and API versions, compiler options and established conventions. Check that new constructs compile on its supported toolchain. Keep visibility narrow and public types deliberate. Check callers before changing names used in named arguments, defaults, inferred return types or exposed data classes. For published APIs, check [source, binary and behavioral compatibility](https://kotlinlang.org/docs/api-guidelines-backward-compatibility.html) separately.

For `*.gradle.kts`, identify the settings, project or plugin behavior being changed. Preserve unrelated build logic and verify the affected configuration or task. For example, when changing a [repository](https://docs.gradle.org/current/userguide/declaring_repositories_basics.html), check its scope and resolution order. For other scripts, preserve the script host's inputs, outputs and side effects.

## Represent the domain

- Keep [nullability](https://kotlinlang.org/docs/null-safety.html) meaningful. Use a safe call or an explicit branch for absence. Apply a default only where the contract equates it with absence. Check whether a chain such as `value?.transform() ?: fallback` also replaces a valid null result from the transform.
- For a closed set of outcomes, follow the project's enum or [sealed hierarchy](https://kotlinlang.org/docs/sealed-classes.html). Prefer an exhaustive `when` expression with explicit cases where possible so a new case surfaces at compilation. Check each distinct result, including absence.

## Make ownership visible

- Prefer `val` and [read-only collections](https://kotlinlang.org/docs/collections-overview.html) for readers. Aliases may still mutate the contents. A [data class copy](https://kotlinlang.org/docs/data-classes.html) is shallow. When callers need a snapshot, isolate mutable elements as well as the container and check that later writes leave the snapshot intact.
- Choose collection operations that preserve required ordering, duplicates and cardinality. For example, `mapNotNull` drops missing results and can break positional correspondence.
- Choose [scope functions](https://kotlinlang.org/docs/scope-functions.html) by what should be returned. `apply` and `also` return the object, while `let` and `run` return the block result. Use named locals when nested receivers obscure which object changes.
