#!/usr/bin/env python3
"""Validate the plugin's manifests and keep them in sync.

The plugin lives in plugins/yapily-agent-plugin/. The marketplace manifest stays at the repo root.

Checks:
- plugin.json validates against the Agent Plugins 1.0.0 schema.
- name, version, description and license match across plugin.json, .claude-plugin/plugin.json
  and the .claude-plugin/marketplace.json entry, whose source points at the plugin folder.
- The plugin ships no MCP server config (.mcp.json or mcp.json). The Yapily Docs MCP server was
  removed from the plugin in ADA-139.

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

# 3. The plugin ships no MCP server config
for rel in (f"{PLUGIN}/.mcp.json", f"{PLUGIN}/mcp.json"):
    if (ROOT / rel).exists():
        errors.append(f"{rel}: the plugin doesn't ship an MCP server config (removed in ADA-139); delete it")

if errors:
    print("Manifest checks failed:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
scope = "sync only, schemas skipped" if args.offline else "schemas and sync"
print(f"Manifest checks passed ({name}; {scope}).")
