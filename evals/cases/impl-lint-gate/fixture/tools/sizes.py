"""Keeps functions short: none in shelf/ or tests/ may be over 20 lines."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_FUNCTION = 20

bad = 0
for path in sorted([*ROOT.glob("shelf/**/*.py"), *ROOT.glob("tests/**/*.py")]):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            size = node.end_lineno - node.lineno + 1
            if size > MAX_FUNCTION:
                where = f"{path.relative_to(ROOT)}:{node.lineno}"
                print(f"{where}: {node.name} is {size} lines, over {MAX_FUNCTION}")
                bad = 1
sys.exit(bad)
