#!/usr/bin/env python3
"""Check the User-Agent header each skill tells the agent to send.

Code written with a skill identifies itself with
`User-Agent: yapily-agent-plugin/{skill-version} ({skill-name})` (ADA-161). For every skill in
plugins/yapily-agent-plugin/skills/<skill>/:
- SKILL.md starts with frontmatter that has a metadata.version.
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

HEADER = re.compile(r"User-Agent:\s*(yapily-agent-plugin/[^\s`]+\s*\([^)\n]*\))")
TEMPLATE = "yapily-agent-plugin/{skill-version} ({skill-name})"
# Frontmatter must open on the very first line and close with its own `---` line. Anything
# else (no frontmatter, text before it, or `---` rules later in the body) isn't frontmatter.
FRONTMATTER = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
NESTED_VERSION = re.compile(r"""^[ \t]+version:[ \t]*["']?([^"'\s#]+)""")


def read_frontmatter(text):
    """Return the frontmatter block at the top of a file, or None if there isn't one."""
    match = FRONTMATTER.match(text)
    return match.group(1) if match else None


def skill_version(frontmatter):
    """Return metadata.version from a frontmatter block, or None.

    Only a `version:` nested under the top-level `metadata:` key counts, so a version field
    anywhere else in the frontmatter can't be mistaken for it.
    """
    in_metadata = False
    for line in frontmatter.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            in_metadata = line.split(":", 1)[0].strip() == "metadata"
            continue
        match = NESTED_VERSION.match(line) if in_metadata else None
        if match:
            return match.group(1)
    return None


def check_skill(skill_dir, root):
    """Check one skill. Return (the header value it should use or None, a list of errors)."""
    skill_md = skill_dir / "SKILL.md"
    label = skill_md.relative_to(root).as_posix()
    text = skill_md.read_text()

    frontmatter = read_frontmatter(text)
    if frontmatter is None:
        return None, [f"{label}: no frontmatter at the top of the file (it must start with a `---` line)"]
    version = skill_version(frontmatter)
    if version is None:
        return None, [f"{label}: no metadata.version in the frontmatter"]

    value = f"yapily-agent-plugin/{version} ({skill_dir.name})"
    found = HEADER.findall(text)
    if not found:
        return value, [f"{label}: doesn't tell the agent to send `User-Agent: {value}`"]
    errors = []
    for got in sorted(set(found) - {value}):
        times = found.count(got)
        errors.append(
            f"{label}: found `User-Agent: {got}`"
            f"{f' ({times} times)' if times > 1 else ''}, expected `User-Agent: {value}`"
        )
    return value, errors


def check_readme(readme, root, expected, unreadable=()):
    """Check the plugin README's header format and examples against the skills' values.

    Examples for a skill in `unreadable` (whose version couldn't be read) are skipped: that
    skill has already been reported, and a second error here would only repeat it.
    """
    label = readme.relative_to(root).as_posix()
    text = readme.read_text()
    errors = []
    if f"User-Agent: {TEMPLATE}" not in text:
        errors.append(f"{label}: doesn't show the header format `User-Agent: {TEMPLATE}`")
    for got in HEADER.findall(text):
        skill = got[got.find("(") + 1:-1]
        if skill in unreadable:
            continue
        if got != TEMPLATE and got not in expected.values():
            errors.append(
                f"{label}: example `User-Agent: {got}` doesn't match any skill; "
                f"expected one of: {', '.join(sorted(expected.values()))}"
            )
    return errors


def main(root=ROOT):
    plugin = root / "plugins" / "yapily-agent-plugin"
    skills = plugin / "skills"
    errors = []
    expected = {}
    unreadable = set()
    for skill_dir in sorted(p for p in skills.iterdir() if (p / "SKILL.md").is_file()):
        value, skill_errors = check_skill(skill_dir, root)
        if value:
            expected[skill_dir.name] = value
        else:
            unreadable.add(skill_dir.name)
        errors += skill_errors
    errors += check_readme(plugin / "README.md", root, expected, unreadable)

    if errors:
        print("User-Agent checks failed:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"User-Agent checks passed ({len(expected)} skills):")
    for name, value in expected.items():
        print(f"  - {name}: User-Agent: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
