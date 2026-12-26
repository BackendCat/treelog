"""Replay the root and sibling bytes emitted with each tag."""
from pathlib import Path
import subprocess
import sys

driver, archive = (Path(p).resolve(strict=True) for p in sys.argv[1:])
now = subprocess.check_output([archive], timeout=10)
for tag in ["v0.1.0", "v0.1.1", "v0.1.2"]:
    file = Path(__file__).parent / "paths" / (tag + ".txt")
    assert file.read_bytes() == now, tag
    assert subprocess.check_output([driver, file], timeout=10) == b"yes\nyes\n", tag
    print(tag, "inclusion and consistency match")
