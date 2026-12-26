# Changelog

## 0.1.0 - 2026-12-26

The first version. [docs/guarantees.md](docs/guarantees.md) lists what it promises, and what holds each promise.

- `treelog` checks that an entry is in a log and that a log only grew, says what to do with a new head, and makes the paths for both checks from a log in memory.
- `treelog_note` reads signed notes and checkpoints of C2SP and the heads of Go's checksum database, with Ed25519 keys as logs publish them.
- `examples/go_sum` checks an answer of sum.golang.org.
