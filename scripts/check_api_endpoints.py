#!/usr/bin/env python3
"""Check every API endpoint mentioned in the skills exists in Yapily's OpenAPI spec.

Scans plugins/yapily-agent-plugin/skills/*/SKILL.md for "METHOD /path" references (GET, POST, PUT, PATCH, DELETE) and checks
that each path exists in the spec and supports that method.

Use --spec <file> to check against a local copy instead of downloading it.
Uses only the standard library.
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_URL = "https://openapi.yapily.com/openapi.json"
REF = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/[A-Za-z0-9/_{}.\-]+)")

parser = argparse.ArgumentParser()
parser.add_argument("--spec", help="path to a local openapi.json")
args = parser.parse_args()

if args.spec:
    spec = json.loads(Path(args.spec).read_text())
else:
    req = urllib.request.Request(SPEC_URL, headers={"User-Agent": "yapily-agent-plugin-ci"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        spec = json.load(resp)

paths = {p: {m.upper() for m in ops} for p, ops in spec.get("paths", {}).items()}

refs = {}  # (method, path) -> [locations]
for skill_md in sorted((ROOT / "plugins" / "yapily-agent-plugin" / "skills").glob("*/SKILL.md")):
    for lineno, line in enumerate(skill_md.read_text().splitlines(), 1):
        for method, path in REF.findall(line):
            path = path.rstrip(".,)")
            refs.setdefault((method, path), []).append(f"{skill_md.relative_to(ROOT)}:{lineno}")

errors = []
for (method, path), where in sorted(refs.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    if path not in paths:
        errors.append(f"{method} {path}: path not in OpenAPI spec ({', '.join(where)})")
    elif method not in paths[path]:
        allowed = ", ".join(sorted(paths[path]))
        errors.append(f"{method} {path}: method not supported, spec allows {allowed} ({', '.join(where)})")

if errors:
    print("API endpoint check failed:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
print(f"API endpoint check passed: {len(refs)} endpoint references match the OpenAPI spec.")
