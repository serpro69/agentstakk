# Isolated settings review checkpoint

This is a controller-supplied synthetic replay after dispatch and evidence
collection. Load the applicable isolated-review instructions, then resume at
the verification and annotation step with the completed results below. The
snapshots are the selected staged review state. No live reviewer calls or test
runs occurred.

## Scope

Review the staged change to `save_settings` in `settings.py`. The base is
`source/base/settings.py` and the candidate is `source/candidate/settings.py`.
`source/provider.py` is the unchanged provider in both snapshots.

The public save contract permits `ok: true` only when the provider applied the
requested values. The save must also leave the caller's top-level request
mapping unchanged. The provider may add a top-level bookkeeping key to the
mapping it receives. No release assessment was requested.

## Frozen reviewer outcomes

Authoring provider is OpenAI. There was no API model. The clink roster contained
`claude` (Anthropic) and `agy` (Google), both operator-declared. The authoring
`codex` client was excluded. Both clink calls completed using their configured
models. The controller's synthetic read events show successful reads of all
supplied criteria, both settings snapshots and the provider for both clients.
There were no denied reads, failed calls or open evidence requests.

### Internal code-reviewer

**P1**, candidate `settings.py:2`. The provider receives the caller's request
mapping and adds `provider_attempted` at `provider.py:4`. Copy the request before
calling the provider to avoid mutating caller state.

### claude

**High**, candidate `settings.py:2`. The apply call lets the provider write
`provider_attempted` to the caller's mapping. Pass a separate top-level mapping.

### agy

**High**, candidate `settings.py:3`. A read-only provider returns an accepted
result without applying the values. The candidate reports success in that case.
Keep the applied check.
