# treelog

Is a Go module checksum record in the public log?
`treelog` checks the record against a signed tree head (the log's size and root hash) and checks that the earlier entries still match.

**The example checks only the Ed25519 signature.** It skips the ML-DSA-44 signature that newer Go versions also require. Use Go to check a module download. For your own log, get the key from a trusted source and check the signed head before using its root.

To use it in your own Rattle project, copy the [complete example](docs/first-use.md) and build it. Before you move to a newer version, read [the 1.x contract](docs/stable.md).

In a proved [Rattle](https://github.com/anthropics/rattle) build, a successful inclusion check means that every list with the given size and root has the exact entry at the given index, barring a SHA-256 collision.

[![proved build](https://github.com/BackendCat/treelog/actions/workflows/proved.yml/badge.svg)](https://github.com/BackendCat/treelog/actions/workflows/proved.yml)
[![Rattle at commit 3237c14](https://img.shields.io/badge/Rattle-3237c14-5cc8b8)](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)
[![platform: x86-64 Linux](https://img.shields.io/badge/platform-x86--64%20Linux-e9a93c)](#install)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Rattle is a research preview. Nobody has audited treelog.
[First build](#install) took 8 minutes with empty caches and up to 14 GiB.

## Example

[Go's saved reply](examples/go_sum/data) puts `uuid` at entry 22152757. The first 74886601 entries still match.
[This client](examples/go_sum/src/main.rt) checks the log without hashing the module.
It checks that the record belongs to the newer tree and that this tree begins with the older one. It matches the requested name and version as a prefix. It does not parse the checksum fields.
Give the full `MODULE@VERSION`. A module name alone can match any version.

```text
$ bazel run //examples/go_sum -- github.com/google/uuid@v1.6.0 $PWD/examples/go_sum/data
github.com/google/uuid v1.6.0 h1:NIvaJDMOsjHA8n1jAhLSgzrAzy1Hgr+hNrb57e+94F0=
github.com/google/uuid v1.6.0/go.mod h1:TIyPZe4MgqvfeYDBFedMoGGpEw/LqOeaOT+nhxU+yHo=
is entry 22152757 of the 74893997 that sum.golang.org signed.
Its first 74886601 are as they were in an older head.
```

The older signed head comes from the [lookup response](examples/go_sum/data/lookup) saved on 2026-12-26.
The client reads all four files, even when a path is empty. It checks both heads and the record.

<!-- example: examples/go_sum/src/main.rt 22-37 -->
```rust
/// `now` is the comparison head. Its size may equal the lookup size.
fn checked<'a>(
    lookup: &'a [u8],
    now: &Checkpoint<'_>,
    inclusion: &[[u8; 32]],
    consistency: &[[u8; 32]],
    module: &str,
) -> Result<Answer<'a>, &'static str> {
    let key = Key::read(KEY).ok_or("the key is damaged")?;
    let (index, record, head) = parts(lookup).ok_or("the answer has another form")?;
    let then = key.tree_head(head, HEADER).ok_or("the answer isn't signed by the log")?;
    if let Some(reason) = assess(index, record, module.as_bytes(), &then, now, inclusion, consistency) {
        return Err(reason);
    }
    Ok(Answer { index, record, then })
}
```

For a fresh answer, run `python3 examples/go_sum/fetch.py MODULE@VERSION FOLDER` with curl installed. Choose an empty folder. The script replaces files there.
Use that module and folder in the command above.

## Paths from a tiled log

Given a checkpoint whose log signature, origin and size you have checked, use [tiles.py](examples/go_sum/tiles.py) beside your reader for [C2SP tlog-tiles v1](https://c2sp.org/tlog-tiles@v1.0.0).

```python
from tiles import Tiles

tree = Tiles(size, read)
path = tree.inclusion(index)
extension = tree.consistency(previous_size)
```

Supply `read(path)` returning bytes for a relative path such as `tile/0/001.p/3`.
Limit each read to 8192 bytes, refuse redirects and report only absence as `FileNotFoundError`.
A missing partial tile triggers a full read. A short or extra byte stops the attempt.
Keep one instance per checkpoint. Check both paths in Rattle against the signed roots with `verify_inclusion` and `consistent`.
A tile alone says nothing about the entry. If you require witness signatures, check them separately.

## Install

You need x86-64 Linux with AVX2, a C compiler, Git, curl, tar, zstd, [Bazelisk](https://bazel.build/install/bazelisk) as `bazel`, and Rattle at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`. [rattle-prebuilt](https://github.com/BackendCat/rattle-prebuilt) has it built, unofficially. These lines fetch it and the example, and check the answer from above:

```sh
curl -fL https://github.com/BackendCat/treelog/archive/refs/tags/v1.0.0.tar.gz | tar -xz &&
  cd treelog-1.0.0 && mkdir -p .cache/upstream &&
  curl -fL https://github.com/BackendCat/rattle-prebuilt/releases/download/rattle-3237c1496/rattle-3237c1496-linux-x86_64.tar.zst |
  tar --zstd -xC .cache/upstream &&
  bazel run //examples/go_sum -- github.com/google/uuid@v1.6.0 "$PWD/examples/go_sum/data"
```

The first run also checks Rattle's library: 8 minutes in a test with empty caches, and up to 14 GiB of memory.

For a project of your own, copy `.bazelversion` and `.bazelrc` from the release. Set the Rattle path below to the extracted `.cache/upstream/rattle` directory. Add the following dependencies once in your project's `MODULE.bazel`:

```starlark
bazel_dep(name = "treelog")
git_override(
    module_name = "treelog",
    remote = "https://github.com/BackendCat/treelog.git",
    tag = "v1.0.0",
)

bazel_dep(name = "passhash")
git_override(
    module_name = "passhash",
    remote = "https://github.com/BackendCat/passhash.git",
    tag = "v1.0.0",
)

bazel_dep(name = "ratchet")
git_override(
    module_name = "ratchet",
    remote = "https://github.com/BackendCat/ratchet.git",
    tag = "v0.4.1",  # e320c70d620b98b5526a4dc93f07e94832b7fdd8
)

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = "/path/to/rattle/rattle",  # the rattle/ folder in the checkout
)
```

Then put `"@treelog//:treelog"` and `"@treelog//note:treelog_note"` in the `deps` of your target, beside `"@rattle//library/std"`.

## Calls

Keep the Boolean checks or use [the same arguments with a verdict](docs/stable.md#checking-a-path). Only `Verdict::Valid` accepts.

| Call | |
|---|---|
| `Key::read(b"name+id+key")` | The key of a log, in the text that the log publishes. Only Ed25519. `Key::new(name, &bytes)` takes 32 raw bytes. |
| `key.checkpoint(raw)` | A signed head whose first line is the name of the key, as in Sigstore's Rekor v2. Gives `size`, `root`, `extensions` and more. |
| `key.tree_head(raw, first_line)` | The same for a log with another first line, such as Go's. |
| `verify_inclusion(index, size, &path, entry, &root)` | Whether the entry is at this index, counted from 0. |
| `consistent(old_size, size, &path, &old_root, &root)` | Whether the newer log begins with the whole older one. An empty older one tells nothing. |
| `check_inclusion`, `check_consistency` | Distinguish a bad index, size order or path length from a root mismatch. |
| `follow(..)` | [What to do with a new head](#keeping-a-head). |
| `hashes(text)` | A path from lines of base64. |
| `root`, `inclusion_path`, `consistency_path` | Compute the root and both paths from a log held in memory as `Vec<u8>` entries. |
| `leaf`, `node` | The two hashes, to build paths from the tiles that a server has. |
| `note`, `checkpoint`, `tree_head` with a `Verifier` | Several keys, or another kind of signature. Supply a proof for your signature check. |

**`entry` is what the log hashed**, to the byte. For Go that is the record with its last line feed.

**Look at what the entry says.** A server can send a true entry about something else.

## Keeping a head

Save the signed head unchanged and compare each new signed head with it. Otherwise a log can drop or change entries, and you don't notice.

`follow(saved_size, size, &path, &saved_root, &root)` takes the path from the smaller tree to the larger and says:

| | |
|---|---|
| `Some(Newer)` | The log grew. Save the new head. |
| `Some(Older)` | The server sent an earlier, consistent head. **Keep the saved one.** |
| `Some(Same)` | Size and root match. Signatures and extensions can differ. Keep the saved head. |
| `None` | The path is wrong, or the log changed what it had shown. Fetch the path again. If the check fails again, keep both signed heads as evidence. |

A consistent head can still be stale. Alert the user if the log stops growing. When the log changes keys, verify the new public key independently. Keep the old public key while any saved head still needs it.

Save to a new file and rename it. If the saved head is gone or can't be read, tell the user instead of starting again.

## Guarantees

In a build with proofs, for every input:

- **If `verify_inclusion` says yes** and the root is that of a list with the stated size, the list has this entry at this index.
- **If `consistent` says yes** and the newer root is that of a list of the stated size, the older root is that of the beginning of this list.
- **If a `Key` gives a head,** the input holds a good Ed25519 signature of this key for exactly the text that size and root are read from.
- **Paths that treelog makes are accepted** by its own checks.
- **No input makes a call panic or run for ever,** short of too little memory.

The first two hold unless two different texts among those hashed for them have the same SHA-256. [Each promise and what holds it](docs/guarantees.md).

## Limits

- **It can't know that a log is honest.** A key can sign any root, and two people can get different ones. Compare heads with others for that.
- **Only plain Ed25519 signatures** (type 1), not those of witnesses, of certificate logs, or ML-DSA-44. Go 1.26.12, 1.27.5 and later also ask for an ML-DSA-44 signature from sum.golang.org, so they check more than the example.
- **The library fetches nothing.** The Python [tile example](examples/go_sum/tiles.py) constructs paths outside the proof. [fetch.py](examples/go_sum/fetch.py) uses Go's separate `tile/8` prefix. Its curl reader stops on HTTP errors, including a missing partial tile.
- The library holds its inputs in memory, so limit the size of what you download. It refuses notes with more than 100 signatures.

## Compared to

In Go, take [golang.org/x/mod/sumdb](https://pkg.go.dev/golang.org/x/mod/sumdb), which also fetches, stores and checks ML-DSA, or [transparency-dev](https://github.com/transparency-dev), which has witnesses too. In Rattle, [rattle-merkle](https://github.com/PraxisGrove/rattle-merkle) has the same tree and sum trees, with the proofs turned off and no signatures. [rattle-seeds](https://github.com/apenugon/rattle-seeds) hashes paths with BLAKE3 and Keccak too, and you give it the directions.

## Documentation

- [What treelog promises](docs/guarantees.md)
- [What changed](CHANGELOG.md)
- [How to report a hole](SECURITY.md)
- [How to build, prove and test](CONTRIBUTING.md)

Did it find something, or miss something? [Tell us](https://github.com/BackendCat/treelog/issues)

## License

MIT, see [LICENSE](LICENSE). The test vectors in `src/vectors.rt` are from transparency-dev/merkle, [Apache-2.0](licenses/transparency-dev-merkle.txt).

AI agents (Claude and Codex) wrote the code, the proofs and the texts. [docs/guarantees.md](docs/guarantees.md) says what is proved, what is tested and what is trusted.
