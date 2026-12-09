#!/usr/bin/env python3
"""Check the User-Agent header each skill tells the agent to send.

Code written with a skill identifies itself with
`User-Agent: yapily-agent-plugin/{skill-version} ({skill-name})` (ADA-161). For every skill in
plugins/yapily-agent-plugin/skills/<skill>/:
- SKILL.md mentions the header at least once.
- Every mention uses that skill's own folder name and its metadata.version.
Also checks the plugin README:
- It shows the header format with the {skill-version} and {skill-name} placeholders.
- Every concrete example in it matches a real skill and that skill's current version.

Uses only the standard library.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "yapily-agent-plugin"
SKILLS = PLUGIN / "skills"
README = PLUGIN / "README.md"

HEADER = re.compile(r"User-Agent:\s*(yapily-agent-plugin/[^\s`]+\s*\([^)\n]*\))")
TEMPLATE = "yapily-agent-plugin/{skill-version} ({skill-name})"
VERSION = re.compile(r'^\s*version:\s*"?([^"\s]+)"?\s*$', re.M)


def rel(path):
    return path.relative_to(ROOT).as_posix()


def expected_value(skill_dir):
    """The header value a skill should use, or None if its metadata.version is missing."""
    frontmatter = skill_dir.joinpath("SKILL.md").read_text().split("---")[1]
    match = VERSION.search(frontmatter)
    return f"yapily-agent-plugin/{match.group(1)} ({skill_dir.name})" if match else None


errors = []
expected = {}

for skill_dir in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
    skill_md = skill_dir / "SKILL.md"
    value = expected_value(skill_dir)
    if value is None:
        errors.append(f"{rel(skill_md)}: no metadata.version in the frontmatter")
        continue
    expected[skill_dir.name] = value
    found = HEADER.findall(skill_md.read_text())
    if not found:
        errors.append(f"{rel(skill_md)}: doesn't tell the agent to send `User-Agent: {value}`")
    for got in sorted(set(found) - {value}):
        times = found.count(got)
        errors.append(
            f"{rel(skill_md)}: found `User-Agent: {got}`"
            f"{f' ({times} times)' if times > 1 else ''}, expected `User-Agent: {value}`"
        )

readme = README.read_text()
if f"User-Agent: {TEMPLATE}" not in readme:
    errors.append(f"{rel(README)}: doesn't show the header format `User-Agent: {TEMPLATE}`")
for got in HEADER.findall(readme):
    if got != TEMPLATE and got not in expected.values():
        errors.append(
            f"{rel(README)}: example `User-Agent: {got}` doesn't match any skill; "
            f"expected one of: {', '.join(sorted(expected.values()))}"
        )

if errors:
    print("User-Agent checks failed:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
print(f"User-Agent checks passed ({len(expected)} skills):")
for name, value in expected.items():
    print(f"  - {name}: User-Agent: {value}")
