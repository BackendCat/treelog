# treelog

SHA-256 transparency trees and signed checkpoints in Rattle. AnTT proofs
connect the code to the ordered list of log entries and the bytes signed.

| Bazel target | Rattle crate | Operations |
| --- | --- | --- |
| `@treelog//:treelog` | `treelog` | Hash entries, compute a root, make and check inclusion and consistency proofs |
| `@treelog//note:treelog_note` | `treelog_note` | Verify signed notes and read pinned checkpoints or legacy tree heads |

Add `bazel_dep(name = "treelog")` and a local path override for this
checkout to a Rattle workspace that resolves `rattle`, `passhash` and
`ratchet`. The tree target uses passhash SHA-256. The note target also
uses ratchet's base64 codec. Both target x86_64 Linux.

## Checking an entry

Implement [Verifier](note/src/lib.rt) with your trusted keys and signature
algorithm. Supply the expected origin and canonical full log key from your
configuration. Pass the original entry bytes and the bottom-up proof.

```rust
let Some((body, head, keys)) = checkpoint(v, raw, origin, log_key) else {
    return false;
};
let size = head.1;
let root = head.2;
verify_inclusion(index, size, path, entry, &root)
```

Use the same signed size and root for both checks when advancing a saved
checkpoint. For the same log, require
`consistent(old_size, size, proof, &old_root, &root)` before replacing it.
Protect the saved state from rollback. Apply any required witness policy
to the returned keys.

[Guarantees and limits](docs/guarantees.md) gives the statements, trust
assumptions, formats and vector sources. The test targets are
`@treelog//:vectors` and `@treelog//note:notes`.
