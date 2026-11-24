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


def rel(path):
    return path.relative_to(ROOT).as_posix()


def is_int(value):
    # bool is a subclass of int, but `"id": true` isn't a valid id.
    return isinstance(value, int) and not isinstance(value, bool)


def is_non_empty_str(value):
    return isinstance(value, str) and bool(value.strip())


def subdirs(path):
    return sorted(p for p in path.iterdir() if p.is_dir()) if path.is_dir() else []


def check_eval(ev, label, eval_dir):
    """Return the problems with one entry in an eval set's 'evals' list."""
    if not isinstance(ev, dict):
        return [f"{label}: must be an object"]

    errors = []
    if not is_int(ev.get("id")):
        errors.append(f"{label}: 'id' must be an integer")

    for field in ("prompt", "expected_output"):
        if not is_non_empty_str(ev.get(field)):
            errors.append(f"{label}: '{field}' must be a non-empty string")

    files = ev.get("files", [])
    if not isinstance(files, list):
        errors.append(f"{label}: 'files' must be a list")
    else:
        for f in files:
            if not isinstance(f, str) or not (eval_dir / f).exists():
                errors.append(f"{label}: input file not found: {f}")

    assertions = ev.get("assertions")
    if not isinstance(assertions, list) or not assertions:
        errors.append(f"{label}: 'assertions' must be a non-empty list")
    elif not all(map(is_non_empty_str, assertions)):
        errors.append(f"{label}: every assertion must be a non-empty string")

    return errors


def check_eval_set(skill_name):
    """Return (errors, summary line) for one skill's eval set. The summary is None if there are errors."""
    eval_dir = EVALS / skill_name
    errors = []

    truth_path = eval_dir / "api-ground-truth.md"
    if not truth_path.is_file() or not truth_path.read_text().strip():
        errors.append(f"{rel(truth_path)}: missing or empty")

    evals_path = eval_dir / "evals.json"
    where = rel(evals_path)
    try:
        data = json.loads(evals_path.read_text())
    except FileNotFoundError:
        return errors + [f"{where}: missing"], None
    except json.JSONDecodeError as e:
        return errors + [f"{where}: invalid JSON ({e})"], None
    if not isinstance(data, dict):
        return errors + [f"{where}: must be a JSON object"], None

    if data.get("skill_name") != skill_name:
        errors.append(f"{where}: skill_name {data.get('skill_name')!r} != folder {skill_name!r}")

    evals = data.get("evals")
    if not isinstance(evals, list) or not evals:
        return errors + [f"{where}: 'evals' must be a non-empty list"], None

    seen_ids = set()
    for i, ev in enumerate(evals):
        label = f"{where}: evals[{i}]"
        errors += check_eval(ev, label, eval_dir)
        ev_id = ev.get("id") if isinstance(ev, dict) else None
        if is_int(ev_id):
            if ev_id in seen_ids:
                errors.append(f"{label}: duplicate id {ev_id}")
            seen_ids.add(ev_id)

    if errors:
        return errors, None
    n_assertions = sum(len(ev["assertions"]) for ev in evals)
    return [], f"{skill_name}: {len(evals)} evals, {n_assertions} assertions"


def main():
    skills = [p.name for p in subdirs(SKILLS) if (p / "SKILL.md").is_file()]
    errors = []
    summary = []

    if not skills:
        errors.append(f"no skills found under {rel(SKILLS)}/")
    for eval_dir in subdirs(EVALS):
        if eval_dir.name not in skills:
            errors.append(f"{rel(eval_dir)}/: no matching skill in {rel(SKILLS)}/")

    for skill in skills:
        skill_errors, line = check_eval_set(skill)
        errors += skill_errors
        if line:
            summary.append(line)

    if errors:
        print("Eval checks failed:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("Eval checks passed:")
    for line in summary:
        print(f"  - {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
