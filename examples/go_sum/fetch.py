#!/usr/bin/env python3
"""Fetches what the example checks: fetch.py MODULE@VERSION FOLDER

sum.golang.org serves its tree as tiles, 256 hashes at a time. This makes the two proofs out of them. Nothing here has to be
trusted: with a wrong hash the example refuses the proof."""
import base64
import hashlib
import pathlib
import subprocess
import sys
import urllib.parse

SERVER = "https://sum.golang.org"
WIDTH = 256


def get(path):
    done = subprocess.run(["curl", "-sSf", "--max-time", "30", f"{SERVER}/{path}"], stdout=subprocess.PIPE)
    if done.returncode:
        sys.exit(f"no answer for {path}")
    return done.stdout


def split(size):
    """The largest power of two below the size."""
    return 1 << (size - 1).bit_length() - 1


class Tree:
    """The log's tree at one size."""

    def __init__(self, size):
        self.size = size
        self.tiles = {}

    def tile(self, level, number):
        if (level, number) not in self.tiles:
            width = min(WIDTH, (self.size >> 8 * level) - number * WIDTH)
            digits = f"{number:03}"
            digits = digits.zfill(-(-len(digits) // 3) * 3)
            groups = [digits[at:at + 3] for at in range(0, len(digits), 3)]
            path = "/".join([*("x" + group for group in groups[:-1]), groups[-1]])
            part = "" if width == WIDTH else f".p/{width}"
            self.tiles[level, number] = get(f"tile/8/{level}/{path}{part}")
        return self.tiles[level, number]

    def root(self, start, end):
        """The hash of the entries from `start` to before `end`."""
        size = end - start
        if size & size - 1:
            middle = start + split(size)
            return node(self.root(start, middle), self.root(middle, end))
        level = (size.bit_length() - 1) // 8
        at = start >> 8 * level
        hashes = self.tile(level, at // WIDTH)[at % WIDTH * 32:][:(size >> 8 * level) * 32]
        nodes = [hashes[i:i + 32] for i in range(0, len(hashes), 32)]
        while len(nodes) > 1:
            nodes = [node(*nodes[i:i + 2]) for i in range(0, len(nodes), 2)]
        return nodes[0]

    def inclusion(self, index, start=0, end=None):
        """PATH of RFC 6962, section 2.1.1."""
        end = self.size if end is None else end
        if end - start == 1:
            return []
        middle = start + split(end - start)
        if index < middle:
            return [*self.inclusion(index, start, middle), self.root(middle, end)]
        return [*self.inclusion(index, middle, end), self.root(start, middle)]

    def consistency(self, old, start=0, end=None, known=True):
        """SUBPROOF of RFC 6962, section 2.1.2."""
        end = self.size if end is None else end
        if old == end:
            return [] if known else [self.root(start, end)]
        middle = start + split(end - start)
        if old <= middle:
            return [*self.consistency(old, start, middle, known), self.root(middle, end)]
        return [*self.consistency(old, middle, end, False), self.root(start, middle)]


def node(left, right):
    return hashlib.sha256(b"\x01" + left + right).digest()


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
    tree = Tree(size)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "lookup").write_bytes(lookup)
    (folder / "latest").write_bytes(latest)
    for name, proof in ("inclusion", tree.inclusion(index)), ("consistency", tree.consistency(seen)):
        (folder / name).write_text("".join(base64.b64encode(hash).decode() + "\n" for hash in proof))


main()
