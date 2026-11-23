#!/usr/bin/env python3
"""Check each skill's eval set is well formed.

Skills live in plugins/yapily-agent-plugin/skills/<skill>/ and their eval sets in evals/<skill>/,
outside the plugin folder so they don't ship. For every skill:
- evals/<skill>/evals.json exists and parses.
- skill_name matches the folder name.
- every eval has an int id (unique), a non-empty prompt and expected_output, a list of files
  that exist (relative to evals/<skill>/), and a non-empty list of string assertions.
- evals/<skill>/api-ground-truth.md exists and isn't empty.
Also fails if an evals/<skill>/ folder has no matching skill.

Uses only the standard library.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "plugins" / "yapily-agent-plugin" / "skills"
EVALS = ROOT / "evals"
errors = []
summary = []

skill_dirs = sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file())
if not skill_dirs:
    errors.append(f"no skills found under {SKILLS.relative_to(ROOT)}/")

skill_names = {p.name for p in skill_dirs}
for orphan in sorted(p.name for p in EVALS.iterdir() if p.is_dir() and p.name not in skill_names):
    errors.append(f"evals/{orphan}/: no matching skill in {SKILLS.relative_to(ROOT)}/")

for skill in skill_dirs:
    eval_dir = EVALS / skill.name
    rel = eval_dir.relative_to(ROOT)
    evals_path = eval_dir / "evals.json"
    truth_path = eval_dir / "api-ground-truth.md"

    if not truth_path.is_file() or not truth_path.read_text().strip():
        errors.append(f"{rel}/api-ground-truth.md: missing or empty")

    try:
        data = json.loads(evals_path.read_text())
    except FileNotFoundError:
        errors.append(f"{rel}/evals.json: missing")
        continue
    except json.JSONDecodeError as e:
        errors.append(f"{rel}/evals.json: invalid JSON ({e})")
        continue

    where = f"{rel}/evals.json"
    if data.get("skill_name") != skill.name:
        errors.append(f"{where}: skill_name {data.get('skill_name')!r} != folder {skill.name!r}")

    evals = data.get("evals")
    if not isinstance(evals, list) or not evals:
        errors.append(f"{where}: 'evals' must be a non-empty list")
        continue

    seen_ids = set()
    n_assertions = 0
    for i, ev in enumerate(evals):
        label = f"{where}: evals[{i}]"
        ev_id = ev.get("id")
        if not isinstance(ev_id, int):
            errors.append(f"{label}: 'id' must be an integer")
        elif ev_id in seen_ids:
            errors.append(f"{label}: duplicate id {ev_id}")
        seen_ids.add(ev_id)

        for field in ("prompt", "expected_output"):
            if not isinstance(ev.get(field), str) or not ev[field].strip():
                errors.append(f"{label}: '{field}' must be a non-empty string")

        files = ev.get("files", [])
        if not isinstance(files, list):
            errors.append(f"{label}: 'files' must be a list")
        else:
            for f in files:
                if not (eval_dir / f).exists():
                    errors.append(f"{label}: input file not found: {f}")

        assertions = ev.get("assertions")
        if not isinstance(assertions, list) or not assertions:
            errors.append(f"{label}: 'assertions' must be a non-empty list")
        elif not all(isinstance(a, str) and a.strip() for a in assertions):
            errors.append(f"{label}: every assertion must be a non-empty string")
        else:
            n_assertions += len(assertions)

    summary.append(f"{skill.name}: {len(evals)} evals, {n_assertions} assertions")

if errors:
    print("Eval checks failed:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
print("Eval checks passed:")
for line in summary:
    print(f"  - {line}")
