"""Run a smoke check against the installed distribution from a clean directory."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
COMMAND = shutil.which("evalgallerybake")
if not COMMAND:
    raise SystemExit("Install this project's wheel before running the smoke check.")


def run(root, argv, expected=0):
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        argv, cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60
    )
    if result.returncode != expected:
        raise SystemExit(
            f"{argv[0]} returned {result.returncode}: {result.stderr or result.stdout}"
        )
    return result.stdout


def check(root):
    run(root, [COMMAND, "--version"])
    args = [COMMAND, EXAMPLES / "manifest.json", "--out", "gallery.html"]
    run(root, args)
    if (root / "gallery.html").read_bytes() != (EXAMPLES / "gallery.html").read_bytes():
        raise SystemExit("gallery does not match the bundled HTML")
    run(root, args, 2)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
    print("Installed CLI reproduced the offline gallery byte for byte.")
