# What a successful call means

## The tree

The input is an ordered list of byte strings. Use the exact log entry
encoding for your protocol. Each sibling and root is a 32-byte array.
The definition follows [RFC 6962 section 2.1](https://www.rfc-editor.org/rfc/rfc6962#section-2.1)
and [RFC 9162 section 2.1](https://www.rfc-editor.org/rfc/rfc9162#section-2.1)
with SHA-256 from passhash. The tags below are single bytes.

* MTH of the empty list is SHA-256 of the empty byte string.
* MTH of one entry is SHA-256 of 0x00 followed by that entry.
* For n > 1, let k be the largest power of two strictly below n.
  Split at k. Hash 0x01 followed by the left root and then the right root.

[Tree](../specs/Tree.antt) defines this recursion. [The instance](../specs/Lib.antt)
uses k = 2^floor(log2(n - 1)). The code gets the highest set bit with
`leading_zeros`. The proof establishes 0 < k < n <= 2k. The fuel argument
in the definitions only controls recursion. [Root.stable](../specs/Root.antt)
shows that every fuel greater than the list length gives the same root.
The runtime API has no fuel parameter.

## Inclusion

`inclusion_path(i, entries)` returns None for i >= n. Otherwise it returns
the sibling roots from the leaf upwards. PATH recurses into the side
containing i, then appends the other root. Indices start at zero.

`inclusion(i, n, path, entry)` reconstructs a candidate root.
`verify_inclusion` compares it to a supplied root. At each split, the
highest relevant bit decides which side contains i. A right step subtracts
k from both i and n. The recursion takes the last sibling first, then
hashes on return, from the leaf up. A singleton needs no siblings.
An out-of-range index or a short or long proof fails.

[Generate.check-path](../specs/Generate.antt) proves the path for each
entry reconstructs MTH of the input list. [Inclusion.sound and complete](../specs/Inclusion.antt)
relate the verifier to the recursive relation Climbs in both directions.
For a list D of length n with the supplied root, `Inclusion.included`
and `Tree.pinned` give the following implication under the local hash
condition below.

    verify_inclusion(i, n, path, entry, root(D)) = true
      implies get_elem?(D, i) = Some(entry)

## Consistency

`consistency_path(m, entries)` returns None for m > n. SUBPROOF descends
into the left tree for m <= k, appending the right root. Otherwise it
descends into the right tree for m - k and appends the left root. In the
second case the left child is shared by the old and new trees. At the
boundary m = n, use the old root if still known. Otherwise the proof
supplies the subtree root. The verifier checks both reconstructed roots
and consumes the entire proof.

Equal sizes require equal roots and an empty path. The extension to m = 0
requires an empty path and the defined empty root for the old tree.
For n > 0 this case alone says nothing about the new root.

`Generate.check-prefix` proves acceptance for every prefix, including
zero and n. It and `check-path` need no assumption about hash collisions.
For any new log Y of size n, [Prefix.old-root](../specs/Prefix.antt)
proves the first statement below. For any old log X of size m,
`Prefix.append-only` also proves the second. Both use the local condition.

    consistent(m, n, path, a, root(Y)) = true
      implies m <= n and a = root(take(m, Y))

    consistent(m, n, path, root(X), root(Y)) = true
      implies X = take(m, Y)

A pair of arbitrary digests cannot supply the entries of a log. For
example, two equal nonempty sizes and equal digest bytes need no proof
nodes. The first implication requires only a realization of the newer
log. The second identifies the actual entries of both logs.

## Local hash condition

`Apart` says that if two inputs in a set called Seen have equal SHA-256
digests, those inputs are equal. It suffices to include the texts hashed
by the logs in the statement and by this verification. `TreeSeen` covers
the logs. For inclusion add the tagged entry and the node texts in
`PathSeen`. For consistency add the node texts in `Prefix.Trace`. Sibling
digests need no supplied preimages. `Wide` expresses the 32-byte array
shape enforced by the interface. A false entry or changed prefix accepted
against the stated logs would require different texts with the same
digest among those inputs. No global injectivity claim is made.

## Notes and checkpoints

The formats are [C2SP signed-note](https://c2sp.org/signed-note),
[tlog-checkpoint](https://c2sp.org/tlog-checkpoint) and the origin rule
in [tlog-cosignature](https://c2sp.org/tlog-cosignature).

* `note(v, raw)` returns the exact signed bytes and a nonempty list of keys.
  The signed text is UTF-8. Below U+0020 only LF is allowed. The last
  blank line separates the signatures. The LF ending the text stays in
  the signed bytes. Each signature line contains U+2014, space, a nonempty
  key name, space, canonical padded standard base64 and LF. Names exclude
  Unicode whitespace and plus. The decoded bytes start with the four-byte
  key ID in wire order. Malformed lines fail even for unknown signers.
* `checkpoint(v, raw, origin, log_key)` requires the exact configured
  origin and a verified signature by the configured full key. The origin
  follows the name rule and has at most 255 bytes. A repeated pair of
  name and ID fails, including for unknown keys.
* `tree_head(v, raw, header, log_key)` handles a protocol with a literal
  header, such as `go.sum database tree`. It uses the general note rules
  for duplicates and permits spaces in the header. Select the format from
  trusted configuration. Do not retry failed checkpoints as legacy heads.

Both head readers return the body, a tuple of header, size, digest and
extension bytes, and the signer keys. Size is canonical decimal in
0 through 2^64 - 1. The root is canonical base64 of 32 bytes. Size zero
requires the empty root. All extension lines must be nonempty and end in
LF. Keep them opaque unless their meaning and signature coverage are known.

[Signed, Verified and Head](../note/specs/Lib.antt) describe successful
results. The original input equals the returned text, one LF and the
canonical lines of the signatures used in the tally. The returned fields
reconstruct the signed body exactly. [Signers.signers](../note/specs/Signers.antt)
proves distinctness and membership in both directions. A key appears
exactly once if a signature line resolves to it and verifies on the
returned text. An unknown pair is ignored. A bad signature for a known
pair rejects the whole note, even after a good signature from that key.
These are soundness guarantees. There is no general theorem that every
well-formed wire input with acceptable signatures is accepted.

## Caller responsibilities

Use a trusted, unambiguous mapping from the pair of name and ID to a
canonical full key. Aliases must return identical key bytes. Four bytes
of ID alone do not identify a trusted key. The supplied signature checker
receives the key, the exact text and the signature after the ID. Its
correctness is a parameter. Require an algorithm that covers the whole
text for the log key. Some witness schemes omit extensions. No witness
threshold, algorithm selection or key distribution is built in.

Authenticate both sizes and roots. Check consistency against a durable
prior checkpoint for the same log. A single view cannot show whether
other readers saw a different history. The library cannot establish
freshness, availability, or the meaning of an entry. Bound untrusted
input sizes before allocation. The note reader stores signatures and
uses linear searches for duplicates, with quadratic worst-case work in
the signature count. Allow at least 16 signatures for C2SP use. The
proofs assume the Rattle runtime and available resources.

## Reproducible checks

[Tree tests](../src/vectors.rt) adapt the Apache-2.0 vectors from
[transparency-dev/merkle](https://github.com/transparency-dev/merkle/tree/6287513ca898db91fa5e4b151c7a4622714dac2c).
The leaf inputs come from `testonly/constants.go`. The expected roots
and hashes come from `cmd/proofgen/main.go`, `rfc6962/rfc6962_test.go`
and the inclusion and consistency happy-path JSON files 1 through 4
under `testdata`. The generated paths are compared byte for byte.
See the [upstream license](../licenses/transparency-dev-merkle.txt).
[Note tests](../note/src/tests.rt) use a synthetic signature predicate.

Related Rattle work includes [apenugon/rattle-seeds](https://github.com/apenugon/rattle-seeds)
for folding given directions and [PraxisGrove/rattle-merkle](https://github.com/PraxisGrove/rattle-merkle)
for proof generation and sum trees. This package derives directions from
position and size and proves statements about entries, prefixes and
signed bytes.
