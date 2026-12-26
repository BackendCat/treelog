"""Offline checks. Run python3 examples/go_sum/test_tiles.py [absolute-path-to-driver]."""
import hashlib
import pathlib
import subprocess
import sys
import tempfile
import unittest

from tiles import Tiles

DRIVER = pathlib.Path(sys.argv.pop()).resolve() if __name__ == "__main__" and len(sys.argv) == 2 else None


def digest(data):
    return hashlib.sha256(data).digest()


def entry(i):
    return str(i).encode()


def root(leaves):
    if not leaves:
        return digest(b"")
    while len(leaves) > 1:
        pairs = [digest(b"\1" + a + b) for a, b in zip(leaves[::2], leaves[1::2])]
        leaves = pairs + (leaves[-1:] if len(leaves) % 2 else [])
    return leaves[0]


def example(size, available):
    leaves = [digest(b"\0" + entry(i)) for i in range(available)]
    resources = {}
    layer = leaves
    level = 0
    while layer:
        above = []
        for first in range(0, len(layer), 256):
            group = layer[first:first + 256]
            path = f"tile/{level}/{first // 256:03}"
            if len(group) == 256:
                above.append(root(group))
            else:
                path += f".p/{len(group)}"
            resources[path] = b"".join(group)
        layer = above
        level += 1

    def read(path):
        if path not in resources:
            raise FileNotFoundError(path)
        return resources[path]

    return Tiles(size, read), leaves[:size]


def cases(size, available):
    tree, leaves = example(size, available)
    new = root(leaves).hex()
    for index in sorted({0, size // 2, size - 1, min(size - 1, 255)}):
        path = b"".join(tree.inclusion(index)).hex() or "-"
        for value, result in [(entry(index), "yes"), (b"wrong", "no")]:
            yield f"inclusion {index} {size} {path} {value.hex()} {new}", result
    for old in sorted({0, 1, size // 2, size - 1, size}):
        proof = b"".join(tree.consistency(old))
        for path, result in [(proof.hex() or "-", "yes"), ((proof + bytes(32)).hex(), "no")]:
            yield f"consistent {old} {size} {path} {root(leaves[:old]).hex()} {new}", result


class TileTests(unittest.TestCase):
    def test_paths_and_cache(self):
        seen = []

        def read(path):
            seen.append(path)
            if path.endswith(".p/5"):
                raise FileNotFoundError(path)
            return b"z" * 8192

        tree = Tiles(1234067 * 256 + 5, read)
        for _ in range(2):
            self.assertEqual(tree.tile(0, 1234067), b"z" * 160)
        self.assertEqual(seen, ["tile/0/x001/x234/067.p/5", "tile/0/x001/x234/067"])
        Tiles(256, read, "tile/8").tile(0, 0)
        self.assertEqual(seen[-1], "tile/8/0/000")

    def test_no_silent_repair(self):
        for wrong in (31, 33, 8191, 8193):
            seen = []

            def read(path):
                seen.append(path)
                if wrong > 33 and len(seen) == 1:
                    raise FileNotFoundError(path)
                return bytes(wrong)

            with self.assertRaises(ValueError):
                Tiles(1, read).tile(0, 0)
            self.assertEqual(len(seen), 1 if wrong < 34 else 2)

    def test_io_failure(self):
        def denied(path):
            self.assertTrue(path.endswith(".p/1"))
            raise PermissionError(path)

        with self.assertRaises(PermissionError):
            Tiles(1, denied).tile(0, 0)

    def test_bounds(self):
        empty = Tiles(0, self.fail)
        self.assertEqual(empty.consistency(0), [])
        for call in (lambda: empty.inclusion(0), lambda: empty.consistency(1),
                     lambda: empty.tile(0, 0), lambda: Tiles(1 << 64, self.fail)):
            with self.assertRaises(ValueError):
                call()

    def test_paths(self):
        live, _ = example(257, 257)
        retired, _ = example(257, 65536)
        for i in (0, 1, 255, 256):
            self.assertEqual(live.inclusion(i), retired.inclusion(i))
            self.assertEqual(live.consistency(i), retired.consistency(i))

    @unittest.skipUnless(DRIVER, "give the Rattle driver to check the paths")
    def test_replay(self):
        rows = [row for n in (1, 2, 3, 5, 127, 255, 256, 257, 511, 512, 513, 65535, 65536, 65537)
                for row in cases(n, n)]
        rows.extend(cases(257, 65536))
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "cases"
            path.write_text("".join(line + "\n" for line, _ in rows))
            result = subprocess.check_output([DRIVER, path], text=True, timeout=30)
        self.assertEqual(result.splitlines(), [answer for _, answer in rows])


if __name__ == "__main__":
    unittest.main()
