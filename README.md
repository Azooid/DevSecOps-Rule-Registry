# DevSecOps Rule Registry

The catalogue of rules the DevSecOps Control Center reports on: what each rule means, why it matters, how to fix it, how serious it is by default, and which tool diagnostics it covers. It is **MIT-licensed** and lives in its own repository so rules can be versioned, reviewed and reused independently of the platform. The platform includes it as a git submodule and pins an exact version.

A *rule* here is a description plus a mapping, not analysis code. Related diagnostics are grouped under one rule when they are the same problem (for example the dozen insecure-deserialisation diagnostics), so a rule is a concept a person can reason about rather than one entry per tool id. The tools (Roslyn analyzers, Gitleaks, NuGet audit) find problems; the registry says what each finding is. Analyzers we write ourselves come later and will report against the same ids.

## Layout

```
rules/<area>/<id>.yaml     one rule per file; the file name is the rule id
schema/rule.schema.json    the shape every rule must have
aliases.yaml               SARIF tool names that are really a registry tool (for example the C# compiler's SARIF name is roslyn)
bundle/<language>.json     the release bundles, one per rules/ folder (csharp.json, secrets.json, ...), committed, each with its .sha256; the platform embeds them
bundle/all.json            a small index of the bundles above (file, rule count, sha256), with its own .sha256; the platform uses it to notice a missing or foreign bundle
TODO-csharp.md            what is not mapped yet (compiler warnings, other analyzer packs) and what to verify
tools/rules.py             validate the rules, build the bundle, check it is current
tools/check_examples.py    builds the examples in the rules with the .NET analyzers and checks they fire (needs the .NET SDK)
tools/test_rules.py        tests for the validator and the bundle
VERSION                    registry version (semver)
```

## A rule

```yaml
id: DSO-CS-0001                # stable forever: never reused, never renumbered
name: Method does not use instance state
language: csharp               # csharp | any
type: code-smell               # bug | code-smell | vulnerability | hotspot | secret | dependency
severity: low                  # info | low | medium | high | critical (the default; a profile may override it)
enabledByDefault: true         # false: off until a repository or profile switches it on; its findings are not recorded meanwhile
severityFrom: registry         # registry (default) | tool: each finding keeps the severity its tool or advisory gave it
effortMinutes: 5               # typical time to fix one occurrence
status: active                 # active | deprecated (a deprecated rule names replacedBy)
tags: [maintainability]
summary: One sentence: what is wrong.
rationale: Why it matters.
remediation: How to fix it, and when not to.
sources:                       # the tool diagnostics this rule covers
  - tool: roslyn
    ruleId: CA1822
since: 0.1.0                   # registry version that introduced it
```

Ids are `DSO-<area>-<number>`: `CS` for C#, `SEC` for secrets, `DEP` for dependencies. A tool diagnostic maps to exactly one rule, so a finding always resolves to one place. `ruleId: "*"` means every diagnostic of that tool (used for Gitleaks and NuGet audit, whose rule ids are open-ended).

## Links, security identifiers and examples

Beyond the fields above, a rule can carry:

```yaml
security: {cwe: [CWE-89], owasp: ['A03:2021']}   # for a weakness: identifiers only (CWE entries, OWASP Top 10 2021)
examples:                                        # optional; the harness below proves them
  diagnostics: [CA2100]                          # the bad code must produce each of these, the good code none
  bad: |
    ...code with the problem...
  good: |
    ...the same thing done safely...
```

- **Links to the tool's own documentation are derived, not written.** `tools/rules.py` works out each source's package and documentation page from its id (`CA2100` is `.../quality-rules/ca2100`) and puts both beside the source in the bundle, plus up to six of the links in the rule's `references`, which the platform already shows as "Read more". Exceptions (a page not named after its id) go in `PAGE_NAMES`; a one-off can be set with `docs:` on a source. The CA links were checked against Microsoft's rule table.
- **`python tools/check_examples.py`** builds every example with the .NET analyzers, the way a scan does (Recommended mode plus the security diagnostics the platform switches on, read from `JobPlanner.cs`), and fails if a bad example misses a diagnostic or a good one triggers it. `--list` shows which rules have no example; `--mode=All` helps tell "switched off in the scan" from "the example is wrong". It needs the .NET SDK and is not part of the unit tests.
- Example code follows the same originality rule as the text.

## Writing rules: the originality rule

**Rule text must be written from scratch.** Do not copy or paraphrase closely from another rule set, documentation or vendor. Some of those are not open source, and the platform must stay free of licence obligations. In particular nothing may come from SonarSource (SonarQube, SonarLint, SonarAnalyzer, RSPEC) or from Semgrep's rule registry.

Refer to a tool's diagnostic by its id in `sources`; describe the problem in your own words. The validator rejects text that mentions those sources by name. It cannot detect pasted prose that does not, so reviewers must check too.

Make each rule useful on its own: say what is wrong, say why a person should care, and say how to fix it **and when not to**.

## Changing rules

- **Add** a rule: new file with the next free number in its area, `since` set to the version you are about to release.
- **Edit** the wording or tags freely. Changing `severity`, `type` or `sources` changes how existing findings are classified, so treat it as a behavioural change and note it in the release.
- **Retire** a rule: set `status: deprecated` and `replacedBy`. Never delete a rule file and never reuse an id; findings recorded under an id must stay explainable.

## Checks and releases

```bash
pip install -r requirements.txt     # PyYAML and jsonschema, both MIT
python tools/rules.py validate
python -m unittest discover -s tools -q
python tools/rules.py bundle        # bundle/<language>.json and each .sha256 (commit them all)
python tools/rules.py check         # fails if the committed bundle is out of date
```

**Always regenerate and commit the bundle with your rule change**: CI fails when a file in `bundle/` does not match the rules. To release: bump `VERSION`, merge, and tag `v<version>`. There is one bundle per folder under `rules/`, so a new language is a new folder (and so a new bundle) and does not touch the existing ones. Each bundle stands alone: its rules, its tool-to-rule index, and the SARIF aliases of the tools it uses. The bundles are deterministic (the same rules always give the same bytes), so its checksum identifies the version. The platform pins an exact commit through its submodule, embeds every `bundle/<language>.json`, and verifies each one's checksum when it loads them.

`severityFrom: tool` is for rules whose findings are not all equally serious, such as a vulnerable dependency or a secret: each finding keeps the severity the scanner or advisory gave it, and a repository's own override still wins.
