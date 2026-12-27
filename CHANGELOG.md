# Changelog

## 1.0.1 - Unreleased

The guide clarifies which fields the caller has to supply and check.

## 1.0.0 - 2026-12-26

Keep 0.1 paths, keys and signed heads. The [1.x contract](docs/stable.md)
lists the stable calls and proof imports. The two new checks return
`Verdict` to distinguish path shape from root mismatch. The Boolean
calls accept the same inputs. The build now uses passhash 1.0.0.

## 0.1.2 - 2026-12-26

Use the Python example to build paths from C2SP hash tiles. It checks exact lengths and tries a full tile when a partial tile is missing. The Rattle API and signature support stay the same.
The Go example checks both paths and the requested prefix in its proof.
It now refuses an unreadable file even when an empty path would work.
At equal sizes it no longer calls one head older.

## 0.1.1 - 2026-12-26

Check signed notes beside Attested or git-verify-range with one copy of SHA-512.
Select passhash 0.3.0 and Ratchet 0.4.1 in the root module. The calls and the Go example stay the same.

## 0.1.0 - 2026-12-26

The first version. [docs/guarantees.md](docs/guarantees.md) lists what it promises, and what holds each promise.

- `treelog` checks that an entry is in a log and that a log only grew, says what to do with a new head, and makes the paths for both checks from a log in memory.
- `treelog_note` reads signed notes and checkpoints of C2SP and the heads of Go's checksum database, with Ed25519 keys as logs publish them.
- `examples/go_sum` checks an answer of sum.golang.org.
