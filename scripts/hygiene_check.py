#!/usr/bin/env python3
"""Fail if tracked/staged files include secrets, private media, model weights or oversized blobs.
Usage: scripts/hygiene_check.py [--staged]   (install as hook: scripts/install-hooks.sh)"""
import re
import subprocess
import sys
from pathlib import Path

BAD_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".wav", ".mp3", ".flac", ".aac", ".psd", ".blend",
           ".safetensors", ".ckpt", ".gguf", ".pt", ".pth", ".onnx", ".pem", ".p12", ".key"}
BAD_NAME = re.compile(r"(client_secret|token|credentials|service-account).*\.json$|(^|/)\.env(\.|$)", re.I)
SECRET = re.compile(r"(AIza[0-9A-Za-z_-]{35}|ya29\.[0-9A-Za-z_-]{20,}|1//[0-9A-Za-z_-]{30,}|"
                    r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----|sk-[A-Za-z0-9]{32,}|gh[pousr]_[A-Za-z0-9]{30,})")
MAX = 5 * 1024 * 1024

def files(staged):
    cmd = ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"] if staged else ["git", "ls-files"]
    return [f for f in subprocess.check_output(cmd, text=True).splitlines() if f]

problems = []
for f in files("--staged" in sys.argv):
    p = Path(f)
    if not p.is_file():
        continue
    if p.suffix.lower() in BAD_EXT or BAD_NAME.search(f):
        problems.append(f"{f}: forbidden file type/name")
        continue
    if p.stat().st_size > MAX:
        problems.append(f"{f}: larger than 5 MB")
        continue
    try:
        text = p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    if SECRET.search(text):
        problems.append(f"{f}: looks like it contains a credential")
if problems:
    print("hygiene check FAILED:\n  " + "\n  ".join(problems))
    sys.exit(1)
print("hygiene check ok")
