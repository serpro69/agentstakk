# Standard code review checks

Follow the [shared standard procedure](shared-diff-review-process.md) with
the `review-code` profile phase. The [packet guide](packet-preparation.md)
describes how to load these instructions and the selected guidance.

## Behavior and compatibility

During the procedure’s investigation apply [functional-review.md](functional-review.md)
even without a specification or matching profile. Trace concrete scenarios
and required delivery combinations through unchanged consumers.

## General checks

- **SOLID / architecture:** SRP violations (overloaded modules with unrelated responsibilities), OCP (frequent edits to add behavior instead of extension points), LSP (subclasses that break expectations or require type checks), ISP (wide interfaces with unused methods), DIP (high-level logic tied to low-level implementations). When you propose a refactor, explain _why_ it improves cohesion/coupling and outline a minimal, safe split. If refactor is non-trivial, propose an incremental plan instead of a large rewrite.
- **Security / reliability:** XSS, injection (SQL/NoSQL/command), SSRF, path traversal; AuthZ/AuthN gaps, missing tenancy checks; secret leakage or API keys in logs/env/files; rate limits, unbounded loops, CPU/memory hotspots; unsafe deserialization, weak crypto, insecure defaults; race conditions, check-then-act, TOCTOU, missing locks. Call out both **exploitability** and **impact**.
- **Code quality:** error handling (swallowed exceptions, overly broad catch, missing handling, async errors); performance (N+1 queries, CPU-intensive ops in hot paths, missing cache, unbounded memory); boundary conditions (null/undefined, empty collections, numeric boundaries, off-by-one). Flag issues that may cause silent failures or production incidents.
- **Removal candidates:** propose deletion only when a demonstrated current cost or defect justifies it and required behavior is preserved. A pending task's unreachable scaffold or disabled feature is not, by itself, a removal candidate. Distinguish **safe delete now** vs **defer with plan** when removal is warranted. For warranted removals, provide concrete steps and proportionate validation checkpoints.

## Code review report

In the shared report include **Behavior and Compatibility** with inspected
paths and scenarios, named baselines, evidence limits and applicable Supported,
Blocked, Unknown or Not applicable conclusions. Apply the functional method’s
verdict mapping. Distinguish code correctness from release, migration and
activation readiness. Operational unknowns outside scope do not automatically
downgrade an explicitly scoped code verdict. Include a removal or iteration
plan only when justified.
