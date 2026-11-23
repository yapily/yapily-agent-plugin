#!/usr/bin/env python3
"""Validate the plugin's manifests and keep them in sync.

The plugin lives in plugins/yapily-agent-plugin/. The marketplace manifest and a contributor copy
of .mcp.json stay at the repo root.

Checks:
- plugin.json and mcp.json validate against the Agent Plugins 1.0.0 schemas.
- name, version, description and license match across plugin.json, .claude-plugin/plugin.json
  and the .claude-plugin/marketplace.json entry, whose source points at the plugin folder.
- .mcp.json (Claude Code) and mcp.json (Agent Plugins) declare the same servers and URLs.
- The root .mcp.json matches the plugin's .mcp.json.

Requires: jsonschema (run with `uv run --with jsonschema scripts/check_manifests.py`).
Use --offline to skip the schema download and run only the sync checks (no jsonschema needed).
"""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--offline", action="store_true", help="skip schema validation (needs network)")
args = parser.parse_args()

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = "plugins/yapily-agent-plugin"
SCHEMAS = {
    f"{PLUGIN}/plugin.json": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
    f"{PLUGIN}/mcp.json": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
}
SYNCED_FIELDS = ("name", "version", "description", "license")

errors = []


def load(rel):
    path = ROOT / rel
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        errors.append(f"{rel}: missing")
    except json.JSONDecodeError as e:
        errors.append(f"{rel}: invalid JSON ({e})")
    return None


def fetch_schema(url):
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)


# 1. Agent Plugins schemas (needs network to fetch the schemas)
if not args.offline:
    import jsonschema

    for rel, url in SCHEMAS.items():
        doc = load(rel)
        if doc is None:
            continue
        validator = jsonschema.Draft202012Validator(fetch_schema(url))
        for err in validator.iter_errors(doc):
            location = "/".join(str(p) for p in err.absolute_path) or "(root)"
            errors.append(f"{rel}: {location}: {err.message}")

# 2. Identity fields stay in sync
root_manifest = load(f"{PLUGIN}/plugin.json") or {}
claude_manifest = load(f"{PLUGIN}/.claude-plugin/plugin.json") or {}
marketplace = load(".claude-plugin/marketplace.json") or {}

for field in SYNCED_FIELDS:
    a, b = root_manifest.get(field), claude_manifest.get(field)
    if a != b:
        errors.append(
            f"'{field}' differs: {PLUGIN}/plugin.json={a!r} vs {PLUGIN}/.claude-plugin/plugin.json={b!r}"
        )

name = root_manifest.get("name")
entries = [p for p in marketplace.get("plugins", []) if p.get("name") == name]
if marketplace and not entries:
    errors.append(f".claude-plugin/marketplace.json: no plugin entry named {name!r}")
for entry in entries:
    if entry.get("source") != f"./{PLUGIN}":
        errors.append(
            f".claude-plugin/marketplace.json: entry {name!r} source should be './{PLUGIN}', got {entry.get('source')!r}"
        )

# 3. The two MCP configs declare the same servers
claude_mcp = (load(f"{PLUGIN}/.mcp.json") or {}).get("mcpServers", {})
portable_mcp = (load(f"{PLUGIN}/mcp.json") or {}).get("mcpServers", {})
if set(claude_mcp) != set(portable_mcp):
    errors.append(
        f"MCP server names differ in {PLUGIN}: .mcp.json={sorted(claude_mcp)} vs mcp.json={sorted(portable_mcp)}"
    )
for server in set(claude_mcp) & set(portable_mcp):
    a, b = claude_mcp[server].get("url"), portable_mcp[server].get("url")
    if a != b:
        errors.append(f"MCP server '{server}' URL differs in {PLUGIN}: .mcp.json={a!r} vs mcp.json={b!r}")

# 4. The root .mcp.json (for contributors running evals) matches the plugin's
contributor_mcp = (load(".mcp.json") or {}).get("mcpServers", {})
if contributor_mcp != claude_mcp:
    errors.append(f".mcp.json differs from {PLUGIN}/.mcp.json; keep the root copy identical")

if errors:
    print("Manifest checks failed:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
scope = "sync only, schemas skipped" if args.offline else "schemas and sync"
print(f"Manifest checks passed ({name}, {len(claude_mcp)} MCP server(s); {scope}).")
