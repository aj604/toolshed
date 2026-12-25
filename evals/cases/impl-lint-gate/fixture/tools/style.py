"""Line length and unused imports in shelf/ and tests/."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LINE = 99


def problems(text):
    """Yield (line, message) for each problem in one file."""
    for n, line in enumerate(text.splitlines(), 1):
        if len(line) > MAX_LINE:
            yield n, f"line is {len(line)} characters, over {MAX_LINE}"
    tree = ast.parse(text)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                if (a.asname or a.name).split(".")[0] not in names:
                    yield node.lineno, f"{a.name} is imported but unused"


bad = 0
for path in sorted([*ROOT.glob("shelf/**/*.py"), *ROOT.glob("tests/**/*.py")]):
    for line, message in problems(path.read_text()):
        print(f"{path.relative_to(ROOT)}:{line}: {message}")
        bad = 1
sys.exit(bad)
