# Failures and resource ownership

- Preserve the caller's distinction between expected absence, invalid input and operational failure. Follow the existing nullable, domain result or exception contract. Check a normal value, the expected failure and an unrelated failure that must still reach the caller.
- Keep recovery around the operation that can produce the expected [exception](https://kotlinlang.org/docs/exceptions.html). Catch the specific failure you can handle. Preserve the cause when translating it. A broad catch or blanket result fallback can hide defects or cancellation. Let those propagate.
- Identify who acquires, borrows and releases each resource. For an owned closeable supported by the target, [`use`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/use.html) closes it on success and failure. Otherwise pair acquisition with cleanup in `finally`. Leave borrowed resources open unless ownership transfers.
- Consume lazy results backed by a resource before closing it, or transfer the lifetime explicitly. Check cleanup on early return and failure as well as success. Preserve the original failure if cleanup also fails.
