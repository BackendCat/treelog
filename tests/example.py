#!/usr/bin/env python3
"""Runs the example on its recorded data, whole and then with one byte changed at a time. Usage: tests/example.py PROGRAM"""
import pathlib
import subprocess
import sys
import tempfile

PROGRAM = pathlib.Path(sys.argv[1]).resolve()
DATA = pathlib.Path(__file__).parent.parent / "examples/go_sum/data"
MODULE = "github.com/google/uuid@v1.6.0"
GOOD = """\
github.com/google/uuid v1.6.0 h1:NIvaJDMOsjHA8n1jAhLSgzrAzy1Hgr+hNrb57e+94F0=
github.com/google/uuid v1.6.0/go.mod h1:TIyPZe4MgqvfeYDBFedMoGGpEw/LqOeaOT+nhxU+yHo=
is entry 22152757 of the 74893997 that sum.golang.org signed.
Its first 74886601 are as they were in an older head.
"""
files = {name: (DATA / name).read_bytes() for name in ("lookup", "latest", "inclusion", "consistency")}


def run(changed, module=MODULE):
    with tempfile.TemporaryDirectory() as folder:
        for name, content in (files | changed).items():
            if content is not None:
                (pathlib.Path(folder) / name).write_bytes(content)
        done = subprocess.run([PROGRAM, module, folder], capture_output=True, timeout=20)
    return done.returncode, done.stdout.decode()


assert run({}) == (0, GOOD)
assert subprocess.run([PROGRAM], capture_output=True, timeout=20).returncode == 2
# At equal sizes an empty consistency path is valid. A failed read is still an error.
equal = files["lookup"].split(b"\n\n", 1)[0] + b"\n\n" + files["latest"]
assert run({"lookup": equal, "consistency": None}) == (1, "")
assert run({"lookup": equal, "consistency": b""}) == (
    0, GOOD.split("Its first")[0] + "Both heads cover the same entries.\n"
)
for module in ("github.com/google/uuid@v1.5.0", "github.com/google/uui", "github.com/google/uuid@v1.6.0/go.mod", ""):
    assert run({}, module) == (1, ""), module
assert run({"latest": files["lookup"].split(b"\n\n", 1)[1]})[0] == 1, "an older head with proofs for a newer one"
for name in files:
    assert run({name: None}) == (1, ""), name
    assert run({name: b""}) == (1, ""), name
count = passed = 0
for name, content in files.items():
    # The second signature, of ML-DSA, is of a key that the example doesn't know.
    counted = content.find("\u2014 sum.golang.org yYdA".encode())
    for at in range(len(content)):
        for flip in (1, 32):
            damaged = bytearray(content)
            damaged[at] ^= flip
            status, out = run({name: bytes(damaged)})
            count += 1
            if status == 0:
                assert out == GOOD and 0 <= counted < at, (name, at, flip, out)
                passed += 1
            else:
                assert (status, out) == (1, ""), (name, at, flip, status, out)
print(f"{count} changes of one byte: {count - passed} refused, and {passed} in the signature of the other key change nothing")
