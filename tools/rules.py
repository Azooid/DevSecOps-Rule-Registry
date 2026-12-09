#!/usr/bin/env python3
"""
Validate the rules and build the release bundle.

    python tools/rules.py validate
    python tools/rules.py bundle            # writes bundle/<language>.json and bundle/<language>.json.sha256, one pair per rules/ folder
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
INDEX_NAME = 'all'  # bundle/all.json lists the other bundles; no rules folder may be called this

# Rule text is written from scratch. These names mark material we must not copy from; a mention in a rule's own words
# is almost always a sign of pasted text, so it fails the check. Link to a tool by its rule id, not by its prose.
FORBIDDEN_IN_TEXT = ('sonarsource', 'sonarqube', 'sonarlint', 'rspec', 'semgrep.dev', 'semgrep rules')

# Area part of an id, per language.
AREA = {'csharp': 'CS', 'javascript': 'JS', 'any': None}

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

        examples = rule.get('examples')
        if isinstance(examples, dict):
            own = {x.get('ruleId') for x in rule.get('sources', []) if isinstance(x, dict)}
            for diagnostic in examples.get('diagnostics', []):
                if diagnostic not in own:
                    found.append(f'{rel}: examples.diagnostics {diagnostic} is not one of this rule\'s sources')
            for part in ('bad', 'good'):
                for word in FORBIDDEN_IN_TEXT:
                    if word in str(examples.get(part, '')).lower():
                        found.append(f'{rel}: examples.{part} mentions "{word}"; example code must be original')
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


# Where each tool's own documentation for a diagnostic lives, worked out from the diagnostic id. The registry stores no copy of it:
# a rule links to the page, and the bundle carries the package and the link beside each source.
PACKAGES = [
    (r'CA\d{4}', 'Microsoft.CodeAnalysis.NetAnalyzers', 'https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/{lower}'),
    (r'IDE\d{4}', 'Microsoft.CodeAnalysis.CSharp.CodeStyle', 'https://learn.microsoft.com/dotnet/fundamentals/code-analysis/style-rules/{lower}'),
    (r'CS\d{4}', 'C# compiler', None),
    (r'SYSLIB\d{4}', '.NET SDK', 'https://learn.microsoft.com/dotnet/fundamentals/syslib-diagnostics/{lower}'),
    (r'RCS\d{4}', 'Roslynator.Analyzers', 'https://josefpihrt.github.io/docs/roslynator/analyzers/{id}'),
    (r'MA\d{4}', 'Meziantou.Analyzer', 'https://github.com/meziantou/Meziantou.Analyzer/blob/main/docs/Rules/{id}.md'),
    (r'IDISP\d{3}', 'IDisposableAnalyzers', 'https://github.com/DotNetAnalyzers/IDisposableAnalyzers/blob/master/documentation/{id}.md'),
    (r'VSTHRD\d{3}', 'Microsoft.VisualStudio.Threading.Analyzers', 'https://microsoft.github.io/vs-threading/analyzers/{id}.html'),
    (r'AsyncFixer\d{2}', 'AsyncFixer', None),
]
MAX_DERIVED_LINKS = 6  # a rule that covers twenty diagnostics should not show twenty links


# Diagnostics whose page is not named after their own id. Found by comparing every mapped id with the links in Microsoft's rule table.
PAGE_NAMES = {'CA1865': 'ca1865-ca1867', 'CA1866': 'ca1865-ca1867', 'CA1867': 'ca1865-ca1867'}


def source_info(tool, rule_id):
    """(package, documentation link) for a source diagnostic; None where it is not known."""
    if tool != 'roslyn':
        return None, None
    for pattern, package, docs in PACKAGES:
        if re.fullmatch(pattern, rule_id):
            return package, (docs.format(id=rule_id, lower=PAGE_NAMES.get(rule_id, rule_id.lower())) if docs else None)
    return None, None


def bundle_name(path):
    """The bundle a rule belongs to is the folder it lives in: rules/csharp/... goes to csharp.json."""
    return os.path.relpath(path, RULES_DIR).replace('\\', '/').split('/')[0]


def build_bundle(rules, registry_version, aliases=None, name=None):
    items = []
    index = {}
    for _, rule in sorted(rules, key=lambda r: r[1]['id']):
        item = {k: rule[k] for k in sorted(rule)}
        # The default is written out, so a consumer never has to know it.
        item.setdefault('severityFrom', 'registry')
        item.setdefault('enabledByDefault', True)
        sources, derived = [], []
        for source in rule['sources']:
            entry = {'tool': source['tool'], 'ruleId': source['ruleId']}
            package, docs = source_info(source['tool'], source['ruleId'])
            docs = source.get('docs', docs)
            if package:
                entry['package'] = package
            if docs:
                entry['docs'] = docs
                derived.append(docs)
            sources.append(dict(sorted(entry.items())))
        item['sources'] = sources
        references = list(item.get('references', []))
        references += [d for d in derived[:MAX_DERIVED_LINKS] if d not in references]
        if references:
            item['references'] = references
        items.append(dict(sorted(item.items())))
        for source in rule['sources']:
            index[f'{source["tool"]}:{source["ruleId"]}'] = rule['id']
    bundle = {
        'schemaVersion': 1,
        'registryVersion': registry_version,
        'ruleCount': len(items),
        'rules': items,
        'index': dict(sorted(index.items())),
        'toolAliases': dict(sorted((aliases or {}).items())),
    }
    if name is not None:
        bundle['language'] = name
    return bundle


def build_bundles(rules, registry_version, aliases=None):
    """One bundle per rules/ folder. An alias travels with the bundle of the tool it points at, so every bundle stands alone."""
    groups = {}
    for entry in rules:
        groups.setdefault(bundle_name(entry[0]), []).append(entry)
    if INDEX_NAME in groups:
        raise SystemExit(f'rules/{INDEX_NAME} is not allowed: bundle/{INDEX_NAME}.json is the index of the bundles')
    result = {}
    for name, group in sorted(groups.items()):
        tools = {source['tool'] for _, rule in group for source in rule['sources']}
        mine = {alias: target for alias, target in (aliases or {}).items() if target in tools}
        result[name] = build_bundle(group, registry_version, mine, name)
    return result


def bundle_bytes(bundle):
    return (json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')


def expected_files(rules, registry_version, aliases):
    """File name -> bytes for everything that belongs in bundle/ (each bundle and its checksum)."""
    files = {}
    listing = []
    for name, bundle in build_bundles(rules, registry_version, aliases).items():
        data = bundle_bytes(bundle)
        digest = hashlib.sha256(data).hexdigest()
        files[f'{name}.json'] = data
        files[f'{name}.json.sha256'] = f'{digest}  {name}.json\n'.encode('utf-8')
        listing.append({'language': name, 'file': f'{name}.json', 'ruleCount': bundle['ruleCount'], 'sha256': digest})

    # all.json is only an index of the bundles above: which exist, how many rules each holds, and their checksums.
    index = {'schemaVersion': 1, 'registryVersion': registry_version, 'ruleCount': sum(b['ruleCount'] for b in listing), 'bundles': listing}
    data = bundle_bytes(index)
    files[INDEX_NAME + '.json'] = data
    files[INDEX_NAME + '.json.sha256'] = f'{hashlib.sha256(data).hexdigest()}  {INDEX_NAME}.json\n'.encode('utf-8')
    return files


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

    files = expected_files(rules, version, aliases)

    if argv[1] == 'check':
        present = {n for n in os.listdir(BUNDLE_DIR)} if os.path.isdir(BUNDLE_DIR) else set()
        stale = sorted(present - set(files))
        wrong = []
        for name, data in files.items():
            try:
                with open(os.path.join(BUNDLE_DIR, name), 'rb') as f:
                    if f.read() != data:
                        wrong.append(name)
            except FileNotFoundError:
                wrong.append(name)
        if stale or wrong:
            for name in wrong:
                print(f'FAIL bundle/{name} is missing or out of date')
            for name in stale:
                print(f'FAIL bundle/{name} is not produced by any rules folder; delete it')
            print('run: python tools/rules.py bundle')
            return 1
        print(f'bundle/ is up to date ({len(files) // 2 - 1} bundles and their index)')
        return 0

    os.makedirs(BUNDLE_DIR, exist_ok=True)
    for name in os.listdir(BUNDLE_DIR):
        if name not in files:
            os.remove(os.path.join(BUNDLE_DIR, name))
    for name, data in files.items():
        with open(os.path.join(BUNDLE_DIR, name), 'wb') as f:
            f.write(data)
    for name, bundle in build_bundles(rules, version, aliases).items():
        print(f'wrote bundle/{name}.json ({bundle["ruleCount"]} rules, registry {version})')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
