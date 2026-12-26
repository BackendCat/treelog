# treelog in 1.x

From 0.1.2, keep the Boolean calls and stored data. Update the root
pins for treelog and passhash to v1.0.0 and rebuild with the stated
Rattle compiler. The [caller](first-use.md) shows all dependencies.

## Checking a path

For a reason on failure, change `verify_inclusion` to `check_inclusion`
or `consistent` to `check_consistency`. Keep the arguments. Accept only
`Verdict::Valid`. The Boolean calls return true exactly in this case.

* `BadPath` means an index outside the tree, reversed sizes, or the wrong
  number of hashes. It takes priority over a root mismatch.
* `RootMismatch` means the shape fits but a root comparison failed.
  Check the entry bytes, order, path and signed heads. This result
  alone cannot tell which input was wrong.
* At equal sizes the consistency path must be empty and roots must
  match. From size zero the path must be empty and the old root must be
  SHA-256 of the empty string. For a positive new size this places no
  constraint on the new root.

Authenticate both sizes and roots for the same log. For `follow`, pass
the saved head first, even if the incoming head is older. Use the path
from smaller to larger. Replace the saved head only for `Some(Step::Newer)`.
Keep it on `None`, `Some(Step::Older)` and `Some(Step::Same)`. Equal size
and root say nothing about changes to extensions or signatures.

## Stored data

Keep 0.1 roots and paths unchanged. Index from zero. Use RFC 6962 tree
hashes and paths in leaf-to-root order. Each hash is 32 bytes. For
`hashes`, keep one standard padded base64 hash per line, including
the final LF. The empty path takes zero bytes.

Preserve every byte of entries and signed notes, including line breaks.
Pass the key text to `Key::read` and the expected first line to
`Key::tree_head` without a trailing LF. Keep the trusted public key for
as long as any retained head needs it. Verify a new
key independently. `Key` checks Ed25519 only. A matching note alone
cannot establish freshness, a witness policy or availability of entries.
See [what is accepted and assumed](guarantees.md). There is no private
save format.

## Library and proofs

On x86-64 Linux with AVX2, 1.x keeps these names, signatures and results.

* [`@treelog//:treelog`](../src/lib.rt) keeps `leaf`, `node`, `root`,
  `inclusion_path`, `consistency_path`, the five checks above and the
  variants of `Step` and `Verdict`.
* [`@treelog//note:treelog_note`](../note/src/lib.rt) keeps
  [`Key::read`, `Key::checkpoint` and `Key::tree_head`](../note/src/key.rt),
  the fields of `Checkpoint` and `hashes`.
* Under `Rattle.treelog.specs`, keep `Inclusion.included`,
  `Prefix.old-root`, `Prefix.append-only`, `Generate.check-path` and
  `Generate.check-prefix`. Under `Rattle.treelog_note.specs`, keep
  `SignedWith`, `Head` and `KeyText`. See the [import types](../tests/driver/proofs/Lib.antt).

Other calls, example output, test encodings and generated proof goals
can change. Rebuild downstream proofs when changing compilers.
