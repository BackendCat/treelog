# What treelog promises

About version 0.1.2. *Proof*: AnTT checked the contract or theorem that is named, for every input, in a build with proofs. Theorems are in `specs/` and `note/specs/`, contracts in `src/lib.rt`, `note/src/lib.rt` and `note/src/key.rt`. *Tests* are functions in `src/vectors.rt` and `note/src/tests.rt`, or files in `tests/`.

**The proofs say what a yes means, and hardly ever that it comes.** A program that refuses every note keeps the proofs about notes. That good ones are taken is tested.

## From saved files to the status of go_sum

| Step in [the example](../examples/go_sum/src/main.rt) | How we know |
|---|---|
| Supply the requested name, pinned key and files. | caller, key and system trusted |
| Split the lookup into index, record and head. Require four readable files, including an empty consistency file at equal sizes. Pass the right parts on. | tested |
| Check the signed heads and decode the paths. | proved for accepted inputs by `tree_head` and [hashes](../note/src/lib.rt) |
| Require consistency, inclusion and a matching prefix together. | proved both ways by `assess` and [Matches](../examples/go_sum/specs/Lib.antt) |
| Print the record and return 0 for success, 1 for failure or 2 for missing arguments. | tested, with system calls trusted |

For the given checkpoints, the old tree must agree with the newer one.
The record at the given index must belong to that same newer size and
root. Its bytes must start with the argument with every `@` changed to a
space and one space added at the end. Use the full `MODULE@VERSION`.
A name alone can match a different version. Passing the wrong record
to the printer could still give a misleading success.

## Promises

**Know that an entry is in the log**

| Promise | Held by | Where |
|---|---|---|
| If `verify_inclusion` says yes, and the root is the one of a list of that size, the list has this entry at this index. Unless [SHA-256 fails](#what-we-rely-on) | proof | `Inclusion.included` |
| A path that `inclusion_path` makes is accepted, for each entry | proof | `Generate.check-path` |
| `verify_inclusion` says yes exactly if the steps of RFC 6962 lead from the entry to the root | proof | `Inclusion.sound`, `complete` |
| An index outside the tree, a path too short or too long, and a changed entry are refused | proof; tests | `specs.inclusion`; `inclusion_1` to `inclusion_4`, `boundaries`, `full_width` |
| An inner hash can't pass for an entry | proof, since entries are hashed behind a 0 and inner nodes behind a 1 | `leaf`, `node`, `Tree.pinned` |

**Know that the log only grew**

| Promise | Held by | Where |
|---|---|---|
| If `consistent` says yes, and the newer root is the one of a list of that size, the older root is the one of the beginning of this list. Unless SHA-256 fails | proof | `Prefix.old-root` |
| If `consistent` says yes and both roots come from lists of the stated sizes, the older list is the beginning of the newer unless SHA-256 fails | proof | `Prefix.append-only` |
| A path that `consistency_path` makes is accepted, for each beginning, also the empty one and the whole | proof | `Generate.check-prefix` |
| `follow` says `Older` for a smaller log with a consistent path, so that a program doesn't save it | proof | `follow` |
| `follow` says `None` only if `consistent` refuses, from the smaller to the larger | proof | `follow` |

**Know who signed a head**

| Promise | Held by | Where |
|---|---|---|
| If a `Key` gives a head, a line of the input has its name and id and a signature that Ed25519 accepts for this key and the exact signed text | proof | `Key::checkpoint`, `Key::tree_head` (`SignedWith`) |
| `size`, `root` and `extensions` are what the signed text says, and nothing of the text is left over | proof | `Head` |
| The first line is the one that was asked for | proof | the same |
| A key is only read if it is of Ed25519 and its id belongs to its name and bytes | proof | `Key::read` (`KeyText`) |
| On success the list gives each known signing key once, even under two names. In strict mode a repeated name and id refuses the note | proof | `Signers.signers` |
| One bad signature with the name and id of a known key refuses the note | proof | `tally` |
| A size has one spelling, and one from 2^64 on is refused | proof | `Decimal` |
| What logs publish is read: the example of the standard, heads of sum.golang.org with two signatures, of Rekor v2 with a witness | tests | `published_key`, `rekor`, `tests/example.py` |
| It answers as Go does, on the same text | tests, [with these exceptions](#beside-go) | `tests/judge` |

**Every call**

| Promise | Held by | Where |
|---|---|---|
| No input makes it panic or run for ever. Not if memory runs out | proof | `#![total]` |
| It opens, prints and sends nothing | proof | `#![total]`, and nothing is `#[unconfined]` |
| A note with many signatures costs little: more than 100 are refused | tests | `too_many_signatures` |

## Together

| Promise | Held by | Where |
|---|---|---|
| The caller keeps each signed size and root together | caller responsibility for the library, tested for the example up to `assess` | `Checkpoint` |
| A head that was saved as it came is read again by the same key | proof, since a call depends on nothing else | |
| After the log changes its key, the saved head needs the old one | not promised: keep the old key until a head of the new one was held against the saved head | |
| For two actual trees of the stated sizes under the hash assumption below, a `Newer` step of `follow` keeps the previous entries | proof for each step. Nobody wrote the theorem about many steps | `Prefix.append-only` |

## Beside Go

`tests/judge` asks treelog and golang.org/x/mod 0.44.0 the same questions. On the tested cases within the shared size range, Go accepted what treelog accepted. Go also took:

- unused bits in base64 that aren't zero, and capital letters in the id of a key. The standard forbids both.
- a tree without entries that has another root than the one of RFC 6962, and an empty line behind the root.
- a repeated signature line of one key, without checking the second.
- the ML-DSA-44 signatures of sum.golang.org, which treelog passes over.

Only treelog takes sizes from 2^63 to 2^64 - 1.

## What we rely on

- **SHA-256**, in this sense: among the texts that were hashed for the statement, no two different ones have the same hash. These are the texts of the tree and of the path, and the theorems name them (`Apart`, `TreeSeen`, `PathSeen`, `Trace`). A theorem can't say "SHA-256 has no collisions", since that is false. If somebody finds one, an entry can be swapped for another.
- **That nobody can forge an Ed25519 signature.** Proved is only that the equation of RFC 8032 holds. If the key of the log leaks, any head can be signed.
- **The definitions:** `root_of` in [Tree.antt](../specs/Tree.antt), `rfc` in [Lib.antt](../specs/Lib.antt), and `Signed`, `Head` and `KeyText` in [note/specs/Lib.antt](../note/specs/Lib.antt). Then `Accepts` in [ratchet](https://github.com/BackendCat/ratchet), and SHA-256 in [passhash](https://github.com/BackendCat/passhash).
- **AnTT and Rattle's compiler.** Its [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) lists what is trusted.
- **The key that you put in.** Take it from the source of the client, not from the server that you check.

## What we do not promise

- **That the root of a signed head belongs to any list.** A signature on a size and root says nothing about the existence of a list with those properties.
- **That others see the same log.** Compare heads with them, or use witnesses, which treelog doesn't check.
- **That a head is new.** A server can send an old one for ever. A head has no time in it. Alert when the size stays the same for too long.
- **That the entry is about what you asked.** Read it. The example checks its prefix.
- **A reason for a no.** Each call says only `None` or `false`.
- **That every note that the standard allows is taken.** Known: not with more than 100 signatures, and not if a second good signature repeats name and id in a checkpoint, which the standard forbids.
- **What a `Verifier` of your own means.** The proofs then speak of the check that you wrote down. `Key` is the only one here.
- **A bound on memory.** Notes, paths and entries are copied. Limit them before you call.

## Using another release

The [caller](first-use.md) pins v0.1.2. Within 0.x, public types, error cases
and proof imports may change between minor releases. Rebuild the caller
and its proofs before upgrading. Check any file compatibility promises
separately.
