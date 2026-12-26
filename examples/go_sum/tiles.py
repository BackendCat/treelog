"""Untrusted path construction from C2SP tlog-tiles v1 or Go checksum tiles."""
import hashlib

WIDTH = 256


def split(size):
    """The largest power of two below the size."""
    return 1 << (size - 1).bit_length() - 1


class Tiles:
    """Build paths at a verified checkpoint size. read(path) returns bytes.

    Use FileNotFoundError only for a missing resource. Bound downloads in
    the reader. Verify the paths against signed roots before using them.
    """

    def __init__(self, size, read, prefix="tile"):
        if not 0 <= size < 1 << 64:
            raise ValueError("checkpoint size outside u64")
        self.size = size
        self.read = read
        self.prefix = prefix
        self.tiles = {}

    def tile(self, level, number):
        if not (0 <= level <= 63 and number >= 0):
            raise ValueError("invalid tile address")
        width = min(WIDTH, (self.size >> (8 * level)) - number * WIDTH)
        if width <= 0:
            raise ValueError("tile beyond checkpoint")
        if (level, number) not in self.tiles:
            digits = str(number)
            digits = digits.zfill(-(-len(digits) // 3) * 3)
            groups = [digits[at:at + 3] for at in range(0, len(digits), 3)]
            path = "/".join([self.prefix, str(level), *("x" + g for g in groups[:-1]), groups[-1]])
            if width == WIDTH:
                data = self._read(path, WIDTH)
            else:
                try:
                    data = self._read(f"{path}.p/{width}", width)
                except FileNotFoundError:
                    # A log may retire a partial tile once the full tile exists.
                    data = self._read(path, WIDTH)[:width * 32]
            self.tiles[level, number] = data
        return self.tiles[level, number]

    def _read(self, path, width):
        data = self.read(path)
        if not isinstance(data, bytes) or len(data) != width * 32:
            raise ValueError(f"expected {width * 32} bytes at {path}")
        return data

    def _root(self, start, end):
        """The hash of the entries from `start` to before `end`."""
        if not 0 <= start < end <= self.size:
            raise ValueError("empty or out-of-range subtree")
        size = end - start
        if size & size - 1:
            middle = start + split(size)
            return node(self._root(start, middle), self._root(middle, end))
        level = (size.bit_length() - 1) // 8
        at = start >> 8 * level
        hashes = self.tile(level, at // WIDTH)[at % WIDTH * 32:][:(size >> 8 * level) * 32]
        nodes = [hashes[i:i + 32] for i in range(0, len(hashes), 32)]
        while len(nodes) > 1:
            nodes = [node(*nodes[i:i + 2]) for i in range(0, len(nodes), 2)]
        return nodes[0]

    def inclusion(self, index):
        """PATH of RFC 6962, section 2.1.1."""
        if not 0 <= index < self.size:
            raise ValueError("entry outside checkpoint")
        return self._inclusion(index, 0, self.size)

    def _inclusion(self, index, start, end):
        if end - start == 1:
            return []
        middle = start + split(end - start)
        if index < middle:
            return [*self._inclusion(index, start, middle), self._root(middle, end)]
        return [*self._inclusion(index, middle, end), self._root(start, middle)]

    def consistency(self, old):
        """SUBPROOF of RFC 6962, section 2.1.2."""
        if not 0 <= old <= self.size:
            raise ValueError("old tree outside checkpoint")
        if old == 0:
            return []
        return self._consistency(old, 0, self.size, True)

    def _consistency(self, old, start, end, known):
        if old == end:
            return [] if known else [self._root(start, end)]
        middle = start + split(end - start)
        if old <= middle:
            return [*self._consistency(old, start, middle, known), self._root(middle, end)]
        return [*self._consistency(old, middle, end, False), self._root(start, middle)]


def node(left, right):
    return hashlib.sha256(b"\x01" + left + right).digest()
