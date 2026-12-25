"""The quick local check: tests, style and links."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = {
    "tests": ["-m", "unittest", "discover", "-s", "tests", "-q"],
    "style": ["tools/style.py"],
    "links": ["tools/links.py"],
}

bad = [
    name
    for name, args in STEPS.items()
    if subprocess.run([sys.executable, *args], cwd=ROOT).returncode
]
print(f"check: FAILED ({', '.join(bad)})" if bad else "check: ok")
sys.exit(bool(bad))
