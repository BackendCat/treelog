# Contributing

## Before a change

- Open an issue first for a change of a promise: a clause in a `src/` folder, or a definition in a `specs/` folder. A weaker clause, or a
  precondition, breaks callers' proofs. A stronger clause breaks none.
- No text may sound as if a log were honest, or as if nobody could forge a signature, because of a proof.
- A new feature gets rows in [docs/guarantees.md](docs/guarantees.md), and is held against each row that is there. A row gets weaker only with a line in the
  changelog.

## Setting up

You need x86-64 Linux with AVX2, [Bazelisk](https://bazel.build/install/bazelisk) as `bazel`, a C compiler, Python 3.14 and Go 1.26. Rattle has to
be in `.cache/upstream`, at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` and with its compiler in `rattle/build/rattle`.
[rattle-prebuilt](https://github.com/BackendCat/rattle-prebuilt#on-your-computer) says how to unpack one that is already built.

## Checks

```sh
bazel test //...                                             # builds all with proofs, and runs the tests in Rattle
python3 tests/readme.py                                      # README.md shows the example as it is
python3 tests/example.py bazel-bin/examples/go_sum/go_sum    # the example on real data, whole and with each byte changed
tests/judge/run.sh                                           # the same questions to treelog and to the go command's code
tests/refused/code.sh                                        # plants bugs, which the proved build has to refuse
```

`tests/judge/run.sh 20` asks with 20 seeds instead of 3. Go downloads golang.org/x/mod for it once.

To record new data for the example, run `examples/go_sum/fetch.py MODULE@VERSION examples/go_sum/data`, and change the output in `tests/example.py`, the
README and the date in `examples/go_sum/data/README.md`.

## Rules

- A new function gets its `requires` and `ensures`. The library is `#![total]`: no `partial`, no `unproved`.
- A proof has no hole (`?`) and no `axiom`. A premise is an argument of the theorem, and stands in [docs/guarantees.md](docs/guarantees.md#what-we-rely-on).
- A new planted bug is a patch in `tests/refused/code/PACKAGE/`, with a text that the refusal has to say.
- A definition follows its standard, and names the section. Code that is ported names its source and commit, and its licence is in `licenses/`.
- Comments say why, not what. Text in code and documents is plain ASCII, except for AnTT's own symbols and real output.
