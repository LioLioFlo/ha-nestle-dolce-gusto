"""Install what Home Assistant's own Bluetooth integrations need for the tests."""

import json
import subprocess
import sys
from pathlib import Path

from homeassistant import components

ROOT = Path(components.__path__[0])
seen: set[str] = set()
todo = ["bluetooth"]
requirements: set[str] = set()
while todo:
    if (domain := todo.pop()) in seen:
        continue
    seen.add(domain)
    manifest = json.loads((ROOT / domain / "manifest.json").read_text())
    requirements.update(manifest.get("requirements", []))
    todo += manifest.get("dependencies", [])
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *requirements])
