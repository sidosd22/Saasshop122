"""Release gate: syntax compile + automated tests."""
from pathlib import Path
import os, subprocess, sys

package_root = Path(__file__).resolve().parents[1]
project_root = package_root.parent
print("[1/2] Python compile check")
subprocess.run([sys.executable, "-m", "compileall", "-q", package_root.name], cwd=project_root, check=True)
print("[2/2] Automated engineering tests")
env = {**os.environ, "PYTHONPATH": str(project_root)}
subprocess.run([sys.executable, "-m", "pytest", "-q", str(package_root / "tests")], cwd=project_root, env=env, check=True)
print("RELEASE GATE: PASS")
