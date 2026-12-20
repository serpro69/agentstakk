# Security and privacy method

Assess the protections affected by the selected change. A review of a
spelling correction may need only a sentence explaining why it changes no
permissions, executable instructions or data handling. For a change that
crosses components, follow the operation until you can account for its
effects and the recipients of the data.

## Establish the boundary

Identify who initiates the operation, whose resources or data it concerns,
and what authority the actor should have. Include service identities and
background jobs when relevant. Name the assets, entry points and transitions
between trust domains. Ground the expected protection in the applicable
contract, project policy or documented configuration. Label assumptions.
If policy is missing, explain which conclusion depends on it. Do not invent
legal duties or claim certification.

## Trace access and effects

Follow the selected source through the checks, transformations and side
effects that determine the result. Include unchanged helpers, storage,
consumers and defaults when they enforce or change the protection.

- Check how the system establishes identity and binds the requested action
  and resource to that identity, role and tenant. Distinguish permission to
  use a feature from permission to act on a particular record.
- Compare the authorized path with a relevant restricted case. Check where
  the decision takes effect relative to reads, writes and queued work.
  Consider privilege changes, retries, background execution and abuse of
  legitimate functionality when the change affects those paths.
- For changes to configuration, dependencies or delivery, check effective
  permissions, defaults, handling of secrets, and the source and integrity
  of builds and artifacts. Scope these checks to the affected trust decisions.

## Account for each destination

Trace relevant personal or sensitive fields from collection through use,
storage, access, retention and deletion where affected. For each recipient,
check the stated purpose, minimum necessary fields and actual protection.
Include secondary destinations such as logs, diagnostics, telemetry,
exports, third parties and failure paths. A field allowed in a response
can still be inappropriate in an event emitted by the same operation.

Check the actual representation at each boundary. For example, determine
whether a downstream formatter removes a field before transmission and
whether any earlier copy still contains it. Separate what reaches a local
interface from what is known about remote storage or access.

## Verify and report safely

For each concern, identify the actor or data subject, conditions, expected
protection, observed path, consequence and supporting locations. Check
counterevidence such as a scoped query, a later authorization check before
disclosure or a field allowlist. Explain what an effective safeguard covers.
Separate new exposure from inherited behavior. Recommend a correction that
preserves legitimate use, and check it against the affected paths.

Use safe field names and source coordinates. Never copy secrets, personal
values or sensitive payloads into searches, examples, reports, quotes,
diagnostics or knowledge entries. Mark omissions and any resulting limits.
Respect access restrictions and request only the minimum missing evidence
in redacted form.

Base severity on demonstrated impact. State what the evidence establishes,
what remains unknown and which bounded check would settle a material gap.
Use P0 for a critical impact requiring immediate mitigation, P1 for a
significant defect, P2 for limited impact and P3 for a minor improvement.

- **REQUEST_CHANGES** for a verified P0/P1 or a demonstrated violation of a
  hard requirement, regardless of severity. Retain separate evidence gaps.
- **COMMENT** for a nonblocking actionable issue or material missing evidence
  without a stronger blocker. A denied read alone does not prove a defect.
- **APPROVE** only within supported scope. Identify the decisive protection
  or explain why no security or privacy boundary is affected.

Without evidence of relevant review, report incomplete coverage and withhold
a verdict. Leave unresolved acceptance conditions open even when a reviewer
has completed a narrower assessment.
