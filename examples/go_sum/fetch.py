#!/usr/bin/env python3
"""Fetches what the example checks: fetch.py MODULE@VERSION FOLDER

sum.golang.org serves its tree as tiles, 256 hashes at a time. This makes the two proofs out of them. Nothing here has to be
trusted: with a wrong hash the example refuses the proof."""
import base64
import pathlib
import subprocess
import sys
import urllib.parse

from tiles import Tiles

SERVER = "https://sum.golang.org"


def get(path):
    done = subprocess.run(["curl", "-sSf", "--max-time", "30", f"{SERVER}/{path}"], stdout=subprocess.PIPE)
    if done.returncode:
        sys.exit(f"no answer for {path}")
    return done.stdout


def escaped(name):
    """The server writes a capital letter as ! and the small one."""
    return "".join("!" + letter.lower() if letter.isupper() else letter for letter in name)


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: fetch.py MODULE@VERSION FOLDER")
    module, folder = sys.argv[1], pathlib.Path(sys.argv[2])
    lookup = get(f"lookup/{urllib.parse.quote(escaped(module), safe='/@!')}")
    latest = get("latest")
    index = int(lookup.split(b"\n", 1)[0])
    seen, size = (int(text.split(b"go.sum database tree\n")[1].split(b"\n")[0]) for text in (lookup, latest))
    if seen > size:
        sys.exit("the server sent an older head as its latest one: try again")
    tree = Tiles(size, get, "tile/8")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "lookup").write_bytes(lookup)
    (folder / "latest").write_bytes(latest)
    for name, proof in ("inclusion", tree.inclusion(index)), ("consistency", tree.consistency(seen)):
        (folder / name).write_text("".join(base64.b64encode(hash).decode() + "\n" for hash in proof))


main()
