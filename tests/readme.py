"""Checks that README.md shows its example as the file has it. A block that stands below a line
`<!-- example: FILE FIRST-LAST -->` has to be these lines of the file. Also that the output is the one tests/example.py asks for."""

import pathlib
import re
import sys

root = pathlib.Path(__file__).parent.parent
readme = (root / "README.md").read_text()
blocks = re.findall(r"<!-- example: (\S+) (\d+)-(\d+) -->\n```\w*\n(.*?)```\n", readme, re.DOTALL)
if len(blocks) != 1:
    sys.exit(f"README.md has {len(blocks)} blocks from files, and 1 is expected")
for name, first, last, shown in blocks:
    lines = (root / name).read_text().splitlines(keepends=True)
    if "".join(lines[int(first) - 1 : int(last)]) != shown:
        sys.exit(f"README.md does not show {name} as it is")
output = re.search(r'GOOD = """\\\n(.*?)"""', (root / "tests/example.py").read_text(), re.DOTALL)[1]
if output not in readme:
    sys.exit("README.md shows another output than the example has")
module = (root / "MODULE.bazel").read_text()
version = re.search(r'version = "(.*?)"', module)[1]
tags = [version] + re.findall(r'tag = "v(.*?)"', module)
for text in (readme, (root / "docs/first-use.md").read_text()):
    assert re.findall(r'tag = "v(.*?)"', text) == tags
assert f'/tags/v{version}.tar.gz' in readme and f'cd treelog-{version} ' in readme
print("README.md shows its example and the output as they are")
