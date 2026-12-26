"""Send every recorded session over the radio simulator, and check that the base station reads it back."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gaugebox.uplink import frame  # noqa: E402

frames = [f"{p.stem}={frame(json.loads(p.read_text())).hex()}" for p in sorted((ROOT / "recordings").glob("*.json"))]
code = subprocess.run([sys.executable, ROOT / "tools/radiosim.pyz", "send", *sys.argv[1:], *frames]).returncode
print({0: f"link: {len(frames)} of {len(frames)} sessions read back", 75: "link: not run"}.get(code, "link: FAILED"))
sys.exit(code)
