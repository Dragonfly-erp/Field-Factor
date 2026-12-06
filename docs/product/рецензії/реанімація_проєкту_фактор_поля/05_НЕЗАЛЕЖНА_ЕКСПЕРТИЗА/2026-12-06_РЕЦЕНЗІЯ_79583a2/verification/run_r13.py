#!/usr/bin/env python3
"""Capture an independent exact-code suite result without changing the candidate."""
from datetime import datetime, timezone
from hashlib import sha1, sha256
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

repo = Path(sys.argv[1]).resolve()
target = Path(__file__).resolve().parent
manifest = json.loads((target / "verified_files.json").read_text(encoding="utf-8"))
for row in manifest["files"]:
    content = (repo / row["path"]).read_bytes()
    assert sha1(b"blob "+str(len(content)).encode()+b"\0"+content).hexdigest() == row["git_blob"]
    assert sha256(content).hexdigest() == row["sha256"]
started = datetime.now(timezone.utc).isoformat()
argv = [sys.executable, "-B", "-m", "unittest", "discover", "-s", "перевірки", "-p", "test_r13*.py"]
proc = subprocess.run(argv, cwd=repo, capture_output=True, text=True, encoding="utf-8")
log = proc.stdout + proc.stderr
(target / "r13_independent.log").write_text(log, encoding="utf-8")
count = int(re.search(r"Ran (\d+) tests", log)[1])
assert proc.returncode == 0 and count == 234 and re.search(r"\nOK\s*$", log)
out = {"commit": manifest["commit"], "python": platform.python_version(), "started_utc": started,
       "finished_utc": datetime.now(timezone.utc).isoformat(), "argv": argv, "cwd": str(repo),
       "tests": count, "failures": 0, "errors": 0, "skipped": 0, "exit_code": proc.returncode,
       "verified_git_files": len(manifest["files"]), "log_sha256": sha256(log.encode()).hexdigest(),
       "private_sqlite_present": (repo / "робота/_база_знань/знання.sqlite").exists(),
       "scope": "Exact retrieved Git files; stock fallback constants. Not the private 4914-test suite or real-field A/B/C."}
(target / "r13_independent_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps(out, ensure_ascii=False))
