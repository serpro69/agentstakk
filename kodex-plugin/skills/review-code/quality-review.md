# Implementation quality

Apply these checks to every selected change, including when no profile matches.
Use the supplied profile checklists alongside them, including security guidance.
Report the scope as implementation quality. Dedicated behavior and security/privacy
reviews fall outside this assessment. Make that clear even on a clean result.

## Assess the implementation

Use the selected source and its contracts to establish what the code must
preserve. Where intent is inferred, say so. Follow a caller, dependency or
unchanged consumer far enough to verify a concern or proposed fix. Report
material defects you encounter. A quality verdict makes no claim about release
readiness or comprehensive compatibility.

- **Architecture and SOLID.** Look for unrelated responsibilities, changes
  scattered across modules, broken substitutability, interfaces that burden
  callers with unused operations and policy coupled to implementation details.
  Explain the concrete cost and how a smaller boundary or incremental refactor
  improves cohesion or reduces coupling.
- **Security and reliability.** Check input handling, injection, XSS, SSRF,
  path traversal, unsafe deserialization, authentication, authorization and
  tenant checks. Look for exposed secrets, weak cryptography, insecure defaults,
  unbounded work, missing rate limits and races between a check and a write.
  Verify existing safeguards and describe reachability, exploitability and
  impact without quoting sensitive values.
- **Correctness and maintainability.** Check swallowed errors, broad catches,
  asynchronous failures, misleading success signals and resource cleanup.
  Consider null or empty inputs, numeric limits and off-by-one errors.
  Identify costly queries, repeated work and CPU or memory pressure on real
  paths. Check whether tests exercise the consequential cases.
- **Simplification and removal.** Challenge complexity that serves no stated
  requirement, real input, caller or failure. Name the cost and a simpler safe
  alternative, even when the design proposed the complexity. Check every
  recommendation against required behavior, including normalization, bounded
  recovery, permanent errors and completed operations where relevant. A disabled
  path or pending scaffold alone never justifies deletion. For justified
  removal, distinguish what is safe now from what needs prerequisites and
  give proportionate validation steps.

## Substantiate the verdict

Check the cited lines at the selected revision. Distinguish introduced or
worsened issues from inherited ones. Give the trigger, consequence, supporting
evidence, uncertainty and correction. Reconcile claimed coverage with actual
reads and attribute supplied test results. Missing evidence limits what can
be concluded.

Rate by demonstrated impact. P0 requires critical security, integrity or
availability impact needing immediate mitigation. P1 covers significant
defects or regressions, P2 limited impact or maintainability concerns and
P3 minor improvements.

- **REQUEST_CHANGES** for a verified P0/P1 or a demonstrated hard requirement
  violation, regardless of severity.
- **COMMENT** for an actionable nonblocking issue or missing evidence material
  to the quality decision, absent a stronger blocker.
- **APPROVE** only within evidenced quality coverage. A clean review needs no
  speculative work.
