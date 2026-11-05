#!/usr/bin/env python3
"""Set up this repo: python install.py

- Installs the Python packages the editor needs.
- Checks that rclone is installed and has a Drive remote.
The skill lives in .claude/skills/webtoon-comic, so Claude Code finds it whenever it's started in
this folder; the comic stays in comic/, so every change can be committed.
Works on Windows, macOS and Linux.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is needed.")

    print("packages -> installing flask, pillow, pyyaml, fonttools")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "-q", "-r", str(HERE / "requirements.txt")])
    if r.returncode:
        print("  pip failed; install them yourself: pip install -r requirements.txt")

    if not shutil.which("rclone"):
        print("\nrclone   -> NOT FOUND. Install it from https://rclone.org/install/ then see README.md, step 2.")
    else:
        remotes = subprocess.run(["rclone", "listremotes"], capture_output=True, text=True).stdout.split()
        print(f"rclone   -> found; remotes: {' '.join(remotes) or '(none yet, see README.md step 2)'}")

    starter = "start-editor.cmd" if sys.platform == "win32" else "./start-editor.sh"
    print(f"\nDone. Start the editor with {starter} and open http://127.0.0.1:8780")


if __name__ == "__main__":
    main()
