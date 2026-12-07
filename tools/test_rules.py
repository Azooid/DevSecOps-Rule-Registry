import copy
import json
import os
import unittest

import rules as r

GOOD = {
    'id': 'DSO-CS-0900',
    'name': 'A perfectly reasonable rule',
    'language': 'csharp',
    'type': 'code-smell',
    'severity': 'low',
    'effortMinutes': 5,
    'status': 'active',
    'tags': ['maintainability'],
    'summary': 'Something is wrong in a way worth reporting.',
    'rationale': 'This explains in plain words why the problem matters to the person reading the report.',
    'remediation': 'Do this instead, unless a stated exception applies.',
    'sources': [{'tool': 'roslyn', 'ruleId': 'CA9999'}],
    'since': '0.1.0',
}


def rule(**changes):
    d = copy.deepcopy(GOOD)
    d.update(changes)
    return d


def check(*rule_dicts, version='0.1.0'):
    return r.problems([(os.path.join(r.RULES_DIR, 'csharp', f'{d.get("id", "x")}.yaml'), d) for d in rule_dicts], version)


class EnabledByDefaultTests(unittest.TestCase):
    def test_a_rule_is_on_by_default_and_the_bundle_says_so(self):
        bundle = r.build_bundle([(os.path.join(r.RULES_DIR, 'csharp', 'DSO-CS-0900.yaml'), copy.deepcopy(GOOD))], '0.1.0')
        self.assertTrue(bundle['rules'][0]['enabledByDefault'])

    def test_a_rule_can_be_off_by_default(self):
        off = rule(enabledByDefault=False)
        self.assertEqual([], check(off))
        bundle = r.build_bundle([(os.path.join(r.RULES_DIR, 'csharp', 'DSO-CS-0900.yaml'), off)], '0.1.0')
        self.assertFalse(bundle['rules'][0]['enabledByDefault'])

    def test_it_must_be_a_boolean(self):
        self.assertNotEqual([], check(rule(enabledByDefault='no')))


class ValidationTests(unittest.TestCase):
    def test_a_good_rule_is_valid(self):
        self.assertEqual([], check(GOOD))

    def test_every_real_rule_is_valid(self):
        self.assertEqual([], r.problems(r.load_rules(), r.read_version()))

    def test_missing_and_unknown_fields_are_rejected(self):
        bad = copy.deepcopy(GOOD)
        del bad['remediation']
        bad['surprise'] = 1
        found = ' '.join(check(bad))
        self.assertIn('remediation', found)
        self.assertIn('surprise', found)

    def test_bad_enums_and_ids_are_rejected(self):
        for change in ({'severity': 'urgent'}, {'type': 'smell'}, {'language': 'cobol'}, {'id': 'CS-1'}, {'id': 'dso-cs-0900'}):
            self.assertNotEqual([], check(rule(**change)), change)

    def test_the_file_name_must_be_the_id(self):
        found = r.problems([(os.path.join(r.RULES_DIR, 'csharp', 'DSO-CS-0001.yaml'), GOOD)], '0.1.0')
        self.assertTrue(any('file name must be the rule id' in f for f in found))

    def test_duplicate_ids_are_rejected(self):
        self.assertTrue(any('duplicate id' in f for f in check(GOOD, rule(sources=[{'tool': 'roslyn', 'ruleId': 'CA1'}]))))

    def test_a_csharp_rule_must_use_the_cs_area(self):
        self.assertTrue(any('must use area CS' in f for f in check(rule(id='DSO-SEC-0900'))))

    def test_a_tool_diagnostic_maps_to_exactly_one_rule(self):
        other = rule(id='DSO-CS-0901')
        self.assertTrue(any('already mapped' in f for f in check(GOOD, other)))

    def test_a_wildcard_cannot_share_a_tool_with_specific_ids(self):
        star = rule(id='DSO-CS-0901', sources=[{'tool': 'roslyn', 'ruleId': '*'}])
        self.assertTrue(any('mapped both as "*"' in f for f in check(GOOD, star)))

    def test_text_taken_from_other_rule_sets_is_rejected(self):
        for word in ('SonarSource', 'RSPEC-1234', 'semgrep.dev'):
            self.assertTrue(any('must be original' in f for f in check(rule(rationale=GOOD['rationale'] + f' See {word}.'))), word)

    def test_a_rule_cannot_be_newer_than_the_registry(self):
        self.assertTrue(any('newer than the registry' in f for f in check(rule(since='0.2.0'))))

    def test_a_deprecated_rule_must_name_an_active_replacement(self):
        deprecated = rule(id='DSO-CS-0902', status='deprecated', sources=[{'tool': 'roslyn', 'ruleId': 'CA2'}])
        self.assertNotEqual([], check(deprecated))
        missing_target = rule(id='DSO-CS-0902', status='deprecated', replacedBy='DSO-CS-0777', sources=[{'tool': 'roslyn', 'ruleId': 'CA2'}])
        self.assertTrue(any('replacedBy must name' in f for f in check(GOOD, missing_target)))
        self.assertEqual([], check(GOOD, rule(id='DSO-CS-0902', status='deprecated', replacedBy='DSO-CS-0900', sources=[{'tool': 'roslyn', 'ruleId': 'CA2'}])))

    def test_references_must_be_https(self):
        self.assertNotEqual([], check(rule(references=['http://example.com'])))
        self.assertEqual([], check(rule(references=['https://example.com/x'])))


class AliasTests(unittest.TestCase):
    def test_the_real_aliases_are_valid(self):
        self.assertEqual([], r.alias_problems(r.load_aliases()))

    def test_an_alias_must_point_at_a_registry_tool(self):
        self.assertTrue(any('not a registry tool' in f for f in r.alias_problems({'some-tool': 'made-up'})))

    def test_an_alias_cannot_shadow_a_registry_tool(self):
        self.assertTrue(any('already a registry tool name' in f for f in r.alias_problems({'roslyn': 'roslyn'})))

    def test_an_alias_must_look_like_a_derived_tool_name(self):
        for bad in ('Has Spaces', 'UPPER', '-lead', ''):
            self.assertNotEqual([], r.alias_problems({bad: 'roslyn'}), bad)


class SeverityFromTests(unittest.TestCase):
    def test_severity_from_defaults_to_registry_in_the_bundle(self):
        bundle = r.build_bundle([(os.path.join(r.RULES_DIR, 'csharp', 'DSO-CS-0900.yaml'), copy.deepcopy(GOOD))], '0.1.0')

        self.assertEqual('registry', bundle['rules'][0]['severityFrom'])

    def test_an_unknown_severity_from_is_rejected(self):
        self.assertNotEqual([], check(rule(severityFrom='whatever')))
        self.assertEqual([], check(rule(severityFrom='tool')))

    def test_advisory_and_secret_rules_take_their_severity_from_the_tool(self):
        bundle = r.build_bundle(r.load_rules(), r.read_version())
        by_id = {x['id']: x for x in bundle['rules']}

        self.assertEqual('tool', by_id['DSO-DEP-0001']['severityFrom'])
        self.assertEqual('tool', by_id['DSO-SEC-0001']['severityFrom'])
        self.assertEqual('registry', by_id['DSO-CS-0004']['severityFrom'])


class EnrichmentTests(unittest.TestCase):
    def test_a_microsoft_analyzer_diagnostic_gets_its_package_and_documentation_link(self):
        package, docs = r.source_info('roslyn', 'CA2100')

        self.assertEqual('Microsoft.CodeAnalysis.NetAnalyzers', package)
        self.assertEqual('https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca2100', docs)

    def test_a_diagnostic_that_shares_a_page_links_to_that_page(self):
        self.assertTrue(r.source_info('roslyn', 'CA1866')[1].endswith('/ca1865-ca1867'))

    def test_a_compiler_warning_has_a_package_but_no_invented_link(self):
        self.assertEqual(('C# compiler', None), r.source_info('roslyn', 'CS0162'))

    def test_other_tools_and_unknown_ids_get_nothing(self):
        self.assertEqual((None, None), r.source_info('gitleaks', '*'))
        self.assertEqual((None, None), r.source_info('roslyn', 'XYZ1'))

    def test_the_bundle_puts_the_package_and_link_beside_each_source_and_in_references(self):
        bundle = r.build_bundle([(os.path.join(r.RULES_DIR, 'csharp', 'DSO-CS-0900.yaml'), rule(sources=[{'tool': 'roslyn', 'ruleId': 'CA2100'}]))], '0.1.0')
        item = bundle['rules'][0]

        self.assertEqual('Microsoft.CodeAnalysis.NetAnalyzers', item['sources'][0]['package'])
        self.assertIn(item['sources'][0]['docs'], item['references'])

    def test_a_rule_covering_many_diagnostics_does_not_list_them_all_as_references(self):
        ids = [{'tool': 'roslyn', 'ruleId': f'CA{n}'} for n in range(5000, 5020)]
        bundle = r.build_bundle([(os.path.join(r.RULES_DIR, 'csharp', 'DSO-CS-0900.yaml'), rule(sources=ids))], '0.1.0')
        item = bundle['rules'][0]

        self.assertEqual(r.MAX_DERIVED_LINKS, len(item['references']))
        self.assertEqual(20, len(item['sources']))
        self.assertTrue(all('docs' in x for x in item['sources']))

    def test_security_identifiers_must_have_the_right_shape(self):
        self.assertEqual([], check(rule(security={'cwe': ['CWE-89'], 'owasp': ['A03:2021']})))
        self.assertNotEqual([], check(rule(security={'cwe': ['89']})))
        self.assertNotEqual([], check(rule(security={'owasp': ['A03']})))
        self.assertNotEqual([], check(rule(security={})))

    def test_example_diagnostics_must_be_ones_the_rule_covers(self):
        ok = {'diagnostics': ['CA9999'], 'bad': 'class A { void M() { } }  // no instance use', 'good': 'class A { static void M() { } }  // static'}
        self.assertEqual([], check(rule(examples=ok)))
        self.assertNotEqual([], check(rule(examples={**ok, 'diagnostics': ['CA1822']})))

    def test_every_vulnerability_rule_says_which_weakness_it_is(self):
        # DSO-CS-0036 is a code-access-security corner with no CWE or Top 10 entry that fits it well.
        exempt = {'DSO-CS-0036'}
        missing = [x['id'] for _, x in r.load_rules() if x['type'] == 'vulnerability' and 'security' not in x and x['id'] not in exempt]

        self.assertEqual([], missing)

    def test_every_example_in_the_registry_names_diagnostics_its_rule_covers(self):
        for _, x in r.load_rules():
            if 'examples' in x:
                own = {s['ruleId'] for s in x['sources']}
                self.assertTrue(set(x['examples']['diagnostics']) <= own, x['id'])


class CommittedBundleTests(unittest.TestCase):
    def test_the_committed_bundles_are_what_the_rules_produce(self):
        expected = r.expected_files(r.load_rules(), r.read_version(), r.load_aliases())

        self.assertEqual(sorted(expected), sorted(os.listdir(r.BUNDLE_DIR)), 'run: python tools/rules.py bundle')
        for name, data in expected.items():
            with open(os.path.join(r.BUNDLE_DIR, name), 'rb') as f:
                self.assertEqual(data, f.read(), f'{name}: run python tools/rules.py bundle')

    def test_each_checksum_file_matches_its_bundle(self):
        import hashlib
        for name in os.listdir(r.BUNDLE_DIR):
            if not name.endswith('.json'):
                continue
            with open(os.path.join(r.BUNDLE_DIR, name), 'rb') as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            with open(os.path.join(r.BUNDLE_DIR, name + '.sha256'), encoding='utf-8') as f:
                self.assertEqual(f'{digest}  {name}\n', f.read())

    def test_there_is_one_bundle_per_rules_folder_and_no_rule_is_in_two(self):
        folders = sorted(d for d in os.listdir(r.RULES_DIR) if os.path.isdir(os.path.join(r.RULES_DIR, d)))
        bundles = {}
        for name in folders:
            with open(os.path.join(r.BUNDLE_DIR, name + '.json'), encoding='utf-8') as f:
                bundles[name] = json.load(f)

        self.assertTrue(all(b['language'] == n for n, b in bundles.items()))
        ids = [x['id'] for b in bundles.values() for x in b['rules']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(r.load_rules()), len(ids))
        self.assertTrue(all(i.startswith('DSO-CS-') for i in (x['id'] for x in bundles['csharp']['rules'])))

    def test_all_json_indexes_every_other_bundle_and_nothing_else(self):
        import hashlib
        with open(os.path.join(r.BUNDLE_DIR, 'all.json'), encoding='utf-8') as f:
            index = json.load(f)

        self.assertEqual({'schemaVersion', 'registryVersion', 'ruleCount', 'bundles'}, set(index))
        self.assertEqual(sorted(b['file'] for b in index['bundles']), sorted(n for n in os.listdir(r.BUNDLE_DIR) if n.endswith('.json') and n != 'all.json'))
        for entry in index['bundles']:
            with open(os.path.join(r.BUNDLE_DIR, entry['file']), 'rb') as f:
                data = f.read()
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry['sha256'])
            self.assertEqual(json.loads(data)['ruleCount'], entry['ruleCount'])
        self.assertEqual(len(r.load_rules()), index['ruleCount'])

    def test_the_bundles_carry_the_aliases_and_the_trivy_mapping(self):
        with open(os.path.join(r.BUNDLE_DIR, 'csharp.json'), encoding='utf-8') as f:
            csharp = json.load(f)
        with open(os.path.join(r.BUNDLE_DIR, 'dependencies.json'), encoding='utf-8') as f:
            dependencies = json.load(f)

        self.assertEqual('roslyn', csharp['toolAliases']['microsoft-r-visual-c-compiler'])
        self.assertEqual('DSO-DEP-0001', dependencies['index']['trivy:*'])


class BundleTests(unittest.TestCase):
    def test_the_bundle_is_deterministic_and_indexed(self):
        rules = r.load_rules()
        first = r.bundle_bytes(r.build_bundle(rules, '0.1.0'))
        second = r.bundle_bytes(r.build_bundle(list(reversed(rules)), '0.1.0'))
        self.assertEqual(first, second)
        bundle = json.loads(first)
        self.assertEqual(len(rules), bundle['ruleCount'])
        self.assertEqual('DSO-CS-0001', bundle['index']['roslyn:CA1822'])
        self.assertEqual('DSO-SEC-0001', bundle['index']['gitleaks:*'])
        self.assertEqual('DSO-DEP-0001', bundle['index']['nuget-audit:*'])

    def test_the_index_has_no_collisions(self):
        bundle = r.build_bundle(r.load_rules(), '0.1.0')
        count = sum(len(x['sources']) for x in bundle['rules'])
        self.assertEqual(count, len(bundle['index']))


if __name__ == '__main__':
    unittest.main()
