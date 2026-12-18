"""Create project/starter from project/solution by replacing each marked block with a TODO + stub."""
import re, shutil, sys
from pathlib import Path

SOL = Path(sys.argv[1]); OUT = Path(sys.argv[2])  # solution folder, starter folder
if OUT.exists():
    shutil.rmtree(OUT)  # start clean
shutil.copytree(SOL, OUT, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "generated", "README.md"))  # copy everything
count = 0
for path in OUT.rglob("*.py"):  # every Python file
    lines = path.read_text(encoding="utf-8").split("\n")
    result, inside, indent = [], False, ""
    for line in lines:
        m = re.match(r"^(\s*)# >>> SOLUTION: (.*)$", line)
        if m:  # start of a block: write the TODO and the stub
            inside, indent, count = True, m.group(1), count + 1
            result.append(indent + "# TODO (student): " + m.group(2))
            result.append(indent + 'raise NotImplementedError("TODO: complete this block (see the hint above)")')
            continue
        if re.match(r"^\s*# <<< SOLUTION\s*$", line):  # end of a block
            inside = False
            continue
        if not inside:
            result.append(line)
    path.write_text("\n".join(result), encoding="utf-8")
print("blocks replaced:", count)
