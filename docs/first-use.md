# Check the bytes of a mirror record

This caller uses the public treelog tag `v0.1.2`. The first index is zero. A one-entry tree needs no siblings. The 32-byte root here comes from a known line. In service, authenticate the checkpoint first. A false result alone cannot tell you whether the path or the entry is wrong.

Start in an empty directory on x86-64 Linux with AVX2. Use Bash, Git, GCC, Python 3, curl,
GNU tar, zstd, sha256sum and Bazelisk installed as `bazel`. The compiler
archive is the unofficial Rattle build used in CI. The root module supplies
all overrides, including those needed by dependencies.

```bash
set -euo pipefail
mkdir -p .cache/upstream src proofs
curl -fsSL https://github.com/BackendCat/rattle-prebuilt/releases/download/rattle-3237c1496/rattle-3237c1496-linux-x86_64.tar.zst -o .cache/compiler.tar.zst
echo 'b731d6d0c3fdf9127c165cf757b36b632e22212b0be28afb4628922cb0bb698f  .cache/compiler.tar.zst' | sha256sum -c -
tar --zstd -xf .cache/compiler.tar.zst -C .cache/upstream
echo .cache > .bazelignore
cat > .bazelversion <<'END'
9.3.1
END
cat > .bazelrc <<'END'
build --incompatible_strict_action_env
build --sandbox_default_allow_network=false
build --keep_going
# This takes your options for Rattle's folder.
try-import %workspace%/.cache/upstream/rattle/user.bazelrc
END
cat > MODULE.bazel <<'END'
module(name = "usetreelog")
bazel_dep(name = "treelog")
git_override(
    module_name = "treelog",
    remote = "https://github.com/BackendCat/treelog.git",
    tag = "v0.1.2",
)

bazel_dep(name = "passhash")
git_override(
    module_name = "passhash",
    remote = "https://github.com/BackendCat/passhash.git",
    tag = "v0.3.0",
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
    path = ".cache/upstream/rattle",
)
END
cat > BUILD.bazel <<'END'
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "check",
    deps = ["@treelog//:treelog", "@rattle//library/std"],
)
END
cat > src/main.rt <<'END'
#![targets("x86_64-linux")]

use treelog::{verify_inclusion, leaf};

fn contains_only(entry: &[u8], root: &[u8; 32]) -> bool {
    verify_inclusion(0, 1, &[], entry, root)
}

#[unconfined]
fn main() -> u8 {
    let root = leaf(b"published\n");
    if !contains_only(b"published\n", &root) || contains_only(b"published", &root) { return 1; }
    println!("retain final newline");
    0
}
END
cat > proofs/Lib.antt <<'END'
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
END
bazel build //:check
"$PWD/bazel-bin/check"
```

Expect `retain final newline` and exit status 0. A nonzero exit means a check or
setup step failed.
