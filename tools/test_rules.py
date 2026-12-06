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


class CommittedBundleTests(unittest.TestCase):
    def test_the_committed_bundle_is_what_the_rules_produce(self):
        rules = r.load_rules()
        expected = r.bundle_bytes(r.build_bundle(rules, r.read_version(), r.load_aliases()))

        with open(r.BUNDLE_FILE, 'rb') as f:
            self.assertEqual(expected, f.read(), 'run: python tools/rules.py bundle')

    def test_the_checksum_file_matches_the_bundle(self):
        import hashlib
        with open(r.BUNDLE_FILE, 'rb') as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        with open(r.BUNDLE_FILE + '.sha256', encoding='utf-8') as f:
            self.assertEqual(f'{digest}  rules.json\n', f.read())

    def test_the_bundle_carries_the_aliases_and_the_trivy_mapping(self):
        with open(r.BUNDLE_FILE, encoding='utf-8') as f:
            bundle = json.load(f)

        self.assertEqual('roslyn', bundle['toolAliases']['microsoft-r-visual-c-compiler'])
        self.assertEqual('DSO-DEP-0001', bundle['index']['trivy:*'])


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
