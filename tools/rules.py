#!/usr/bin/env python3
"""
Validate the rules and build the release bundle.

    python tools/rules.py validate
    python tools/rules.py bundle            # writes bundle/rules.json and bundle/rules.json.sha256
    python tools/rules.py check             # fails when the committed bundle is not what the rules produce

The bundle is deterministic: the same rules always give the same bytes, so its checksum identifies a registry version.
It is committed, so the platform can take it straight from this repository without running anything.
"""
import hashlib
import json
import os
import re
import sys

import yaml
from jsonschema import Draft202012Validator

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RULES_DIR = os.path.join(ROOT, 'rules')
SCHEMA = os.path.join(ROOT, 'schema', 'rule.schema.json')
VERSION_FILE = os.path.join(ROOT, 'VERSION')
ALIASES_FILE = os.path.join(ROOT, 'aliases.yaml')
BUNDLE_DIR = os.path.join(ROOT, 'bundle')
BUNDLE_FILE = os.path.join(BUNDLE_DIR, 'rules.json')

# Rule text is written from scratch. These names mark material we must not copy from; a mention in a rule's own words
# is almost always a sign of pasted text, so it fails the check. Link to a tool by its rule id, not by its prose.
FORBIDDEN_IN_TEXT = ('sonarsource', 'sonarqube', 'sonarlint', 'rspec', 'semgrep.dev', 'semgrep rules')

# Area part of an id, per language.
AREA = {'csharp': 'CS', 'any': None}

TEXT_FIELDS = ('name', 'summary', 'rationale', 'remediation')


def load_rules():
    rules = []
    for folder, _, files in os.walk(RULES_DIR):
        for name in sorted(files):
            if not name.endswith('.yaml'):
                continue
            path = os.path.join(folder, name)
            with open(path, encoding='utf-8') as f:
                rules.append((path, yaml.safe_load(f)))
    return sorted(rules, key=lambda r: (r[1] or {}).get('id', ''))


def load_aliases():
    if not os.path.exists(ALIASES_FILE):
        return {}
    with open(ALIASES_FILE, encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def alias_problems(aliases):
    """Each alias names a tool the schema knows, and is not itself a registry tool."""
    with open(SCHEMA, encoding='utf-8') as f:
        tools = json.load(f)['properties']['sources']['items']['properties']['tool']['enum']

    found = []
    if not isinstance(aliases, dict):
        return ['aliases.yaml: not a mapping']
    for alias, target in aliases.items():
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,40}', str(alias)):
            found.append(f'aliases.yaml: "{alias}" must be lower-case letters, digits and hyphens, the way the platform derives a tool name')
        if alias in tools:
            found.append(f'aliases.yaml: "{alias}" is already a registry tool name; an alias must be a different name')
        if target not in tools:
            found.append(f'aliases.yaml: "{alias}" points at "{target}", which is not a registry tool ({", ".join(tools)})')
    return found


def read_version():
    with open(VERSION_FILE, encoding='utf-8') as f:
        version = f.read().strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise SystemExit(f'VERSION must look like 1.2.3, got "{version}"')
    return version


def version_tuple(v):
    return tuple(int(x) for x in v.split('.'))


def problems(rules, registry_version):
    """Returns a list of human-readable problems; empty means the rules are valid."""
    with open(SCHEMA, encoding='utf-8') as f:
        validator = Draft202012Validator(json.load(f))

    found = []
    ids = {}
    sources = {}
    for path, rule in rules:
        rel = os.path.relpath(path, ROOT).replace('\\', '/')
        if not isinstance(rule, dict):
            found.append(f'{rel}: not a mapping')
            continue

        for error in sorted(validator.iter_errors(rule), key=lambda e: list(e.path)):
            where = '.'.join(str(p) for p in error.path) or '(rule)'
            found.append(f'{rel}: {where}: {error.message}')
        if 'id' not in rule:
            continue

        rule_id = rule['id']
        if os.path.splitext(os.path.basename(path))[0] != rule_id:
            found.append(f'{rel}: the file name must be the rule id ({rule_id}.yaml)')
        if rule_id in ids:
            found.append(f'{rel}: duplicate id {rule_id} (also in {ids[rule_id]})')
        ids[rule_id] = rel

        prefix = AREA.get(rule.get('language'))
        area = rule_id.split('-')[1] if rule_id.count('-') == 2 else ''
        if prefix and area != prefix:
            found.append(f'{rel}: a {rule.get("language")} rule id must use area {prefix}, not {area}')

        for field in TEXT_FIELDS:
            text = str(rule.get(field, '')).lower()
            for word in FORBIDDEN_IN_TEXT:
                if word in text:
                    found.append(f'{rel}: {field} mentions "{word}"; rule text must be original, not taken from another rule set')

        if rule.get('since') and version_tuple(rule['since']) > version_tuple(registry_version):
            found.append(f'{rel}: since {rule["since"]} is newer than the registry version {registry_version}')

        for source in rule.get('sources', []):
            key = (source.get('tool'), source.get('ruleId'))
            if key in sources:
                found.append(f'{rel}: {key[0]}:{key[1]} is already mapped by {sources[key]}; a tool diagnostic maps to exactly one rule')
            sources[key] = rule_id

    # A deprecated rule must point at a rule that exists and is not itself deprecated.
    by_id = {r['id']: r for _, r in rules if isinstance(r, dict) and 'id' in r}
    for path, rule in rules:
        if isinstance(rule, dict) and rule.get('status') == 'deprecated':
            target = by_id.get(rule.get('replacedBy'))
            if target is None or target.get('status') == 'deprecated':
                found.append(f'{os.path.relpath(path, ROOT)}: replacedBy must name an existing, active rule')

    # "*" covers a whole tool, so it cannot share a tool with specific ids.
    for tool in {t for t, _ in sources}:
        specific = [r for t, r in sources if t == tool and r != '*']
        if (tool, '*') in sources and specific:
            found.append(f'{tool}: mapped both as "*" and by specific ids ({", ".join(sorted(specific)[:3])}…); choose one')
    return found


def build_bundle(rules, registry_version, aliases=None):
    items = []
    index = {}
    for _, rule in sorted(rules, key=lambda r: r[1]['id']):
        item = {k: rule[k] for k in sorted(rule)}
        # The default is written out, so a consumer never has to know it.
        item.setdefault('severityFrom', 'registry')
        item.setdefault('enabledByDefault', True)
        items.append(dict(sorted(item.items())))
        for source in rule['sources']:
            index[f'{source["tool"]}:{source["ruleId"]}'] = rule['id']
    return {
        'schemaVersion': 1,
        'registryVersion': registry_version,
        'ruleCount': len(items),
        'rules': items,
        'index': dict(sorted(index.items())),
        'toolAliases': dict(sorted((aliases or {}).items())),
    }


def bundle_bytes(bundle):
    return (json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')


def main(argv):
    if len(argv) != 2 or argv[1] not in ('validate', 'bundle', 'check'):
        print(__doc__)
        return 2

    version = read_version()
    rules = load_rules()
    aliases = load_aliases()
    found = problems(rules, version) + alias_problems(aliases)
    if found:
        for line in found:
            print('FAIL', line)
        print(f'{len(found)} problem(s) in {len(rules)} rule(s)')
        return 1

    if argv[1] == 'validate':
        print(f'{len(rules)} rule(s) valid (registry {version})')
        return 0

    data = bundle_bytes(build_bundle(rules, version, aliases))
    digest = hashlib.sha256(data).hexdigest()

    if argv[1] == 'check':
        try:
            with open(BUNDLE_FILE, 'rb') as f:
                committed = f.read()
        except FileNotFoundError:
            committed = b''
        if committed != data:
            print('FAIL bundle/rules.json is missing or out of date; run: python tools/rules.py bundle')
            return 1
        print(f'bundle/rules.json is up to date (sha256 {digest[:16]}…)')
        return 0

    os.makedirs(BUNDLE_DIR, exist_ok=True)
    with open(BUNDLE_FILE, 'wb') as f:
        f.write(data)
    with open(BUNDLE_FILE + '.sha256', 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'{digest}  rules.json\n')
    print(f'wrote bundle/rules.json ({len(rules)} rules, registry {version}, sha256 {digest[:16]}…)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
