# Kotlin test guidance

When an in-scope `.kt` or `.kts` path activates Kotlin, `/kk:test` loads both guides before investigating source, interpreting reports, writing tests or running checks. Build files and reports outside that scope can help identify the owning suite after loading.

## Always load

- [testing.md](testing.md) — Choose behavioral checks, cover Java boundaries and isolate test state.
- [validators.md](validators.md) — Resolve the project and suite, check prerequisites and report execution evidence.

## Conditional

No additional guides apply.
