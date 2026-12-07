"""
Builds the examples in the rules with the .NET analyzers and checks that the rules do what they say.

    python tools/check_examples.py              # check every rule that has an example
    python tools/check_examples.py DSO-CS-0009  # only these rules
    python tools/check_examples.py --list       # which rules have no example yet
    python tools/check_examples.py --mode=All   # build under another analysis mode, to tell "switched off" from "example is wrong"

For each rule with `examples`, the "bad" code must produce every diagnostic named in `examples.diagnostics`, and the "good" code must
produce none of them. All the examples are compiled together in one throwaway project, the way a scan builds a repository: the
.NET analyzers in the Recommended mode, plus the security diagnostics the platform switches on (read from JobPlanner.cs when this
registry sits inside the platform repository, so the two cannot drift apart).

It needs the .NET SDK and the packages the examples use (restored from NuGet the first time). It is not part of the unit tests,
which have to run without a build.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

import rules as registry

JOB_PLANNER = os.path.join(registry.ROOT, '..', 'src', 'Modules', 'Execution', 'Application', 'JobPlanner.cs')

PROJECT = """<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net{major}.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>disable</ImplicitUsings>
    <TreatWarningsAsErrors>false</TreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="System.Data.SqlClient" Version="4.9.0" />
  </ItemGroup>
</Project>
"""

USINGS = """global using System;
global using System.Collections.Generic;
global using System.Data.SqlClient;
global using System.Diagnostics;
global using System.IO;
global using System.IO.Compression;
global using System.Linq;
global using System.Net;
global using System.Net.Http;
global using System.Security.Cryptography;
global using System.Text;
global using System.Xml;
global using Microsoft.AspNetCore.Http;
global using Microsoft.AspNetCore.Mvc;
"""

WARNING = re.compile(r'(?P<file>[^\\/\s()][^()]*?\.cs)\((?P<line>\d+),\d+\): warning (?P<id>[A-Za-z]+\d+)')


def platform_security_ids():
    try:
        with open(JOB_PLANNER, encoding='utf-8') as f:
            text = f.read()
    except FileNotFoundError:
        return []
    m = re.search(r'AnalyzerSecurityDiagnostics\s*=\s*((?:\s*"[^"]*"\s*\+?)+);', text)
    return re.findall(r'[A-Z]+\d+', m.group(1)) if m else []


def with_examples():
    return [(path, rule) for path, rule in registry.load_rules() if isinstance(rule.get('examples'), dict)]


def source_file(rule_id, kind, code):
    ns = f'Example.{rule_id.replace("-", "_")}.{kind}'
    body = code.rstrip() + '\n'
    if not re.search(r'\b(class|record|struct)\s+\w+', body):
        body = 'public static class Snippet\n{\n' + ''.join('    ' + line + '\n' if line.strip() else '\n' for line in body.splitlines()) + '}\n'
    return f'namespace {ns};\n\n{body}'


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('--')]
    mode = next((a.split('=', 1)[1] for a in argv[1:] if a.startswith('--mode=')), 'Recommended')
    if '--list' in argv:
        have = {rule['id'] for _, rule in with_examples()}
        missing = [rule['id'] for _, rule in registry.load_rules() if rule['id'] not in have and rule.get('status') == 'active']
        print(f'{len(have)} rules have an example, {len(missing)} do not')
        return 0

    chosen = [(p, r) for p, r in with_examples() if not args or r['id'] in args]
    if not chosen:
        print('no rule with an example matched')
        return 1

    dotnet = shutil.which('dotnet')
    if dotnet is None:
        print('the .NET SDK is needed to build the examples')
        return 2
    major = subprocess.run([dotnet, '--version'], capture_output=True, text=True).stdout.strip().split('.')[0]

    work = tempfile.mkdtemp(prefix='registry-examples-')
    try:
        with open(os.path.join(work, 'Examples.csproj'), 'w', encoding='utf-8') as f:
            f.write(PROJECT.format(major=major))
        with open(os.path.join(work, 'Usings.cs'), 'w', encoding='utf-8') as f:
            f.write(USINGS)
        with open(os.path.join(work, '.globalconfig'), 'w', encoding='utf-8') as f:
            f.write('is_global = true\n' + ''.join(f'dotnet_diagnostic.{i}.severity = warning\n' for i in platform_security_ids()))

        files = {}
        for _, rule in chosen:
            for kind in ('bad', 'good'):
                name = f'{rule["id"].replace("-", "_")}_{kind}.cs'
                files[name] = (rule['id'], kind)
                with open(os.path.join(work, name), 'w', encoding='utf-8') as f:
                    f.write(source_file(rule['id'], kind, rule['examples'][kind]))

        build = subprocess.run(
            [dotnet, 'build', '--no-incremental', '-v:minimal', '-nologo', '-p:EnableNETAnalyzers=true', '-p:AnalysisLevel=latest', f'-p:AnalysisMode={mode}'],
            cwd=work, capture_output=True, text=True)
        output = build.stdout + build.stderr

        fired = {}
        for m in WARNING.finditer(output):
            key = files.get(os.path.basename(m.group('file')))
            if key:
                fired.setdefault(key, set()).add(m.group('id'))
        errors = [line for line in output.splitlines() if re.search(r'\berror\b', line) and '.cs(' in line]
        if build.returncode != 0 and errors:
            print('the examples do not compile:')
            for line in errors[:15]:
                print(' ', re.sub(r'^.*?[\\/]((?:DSO|Usings)[^\\/]*\.cs)', r'\1', line.strip())[:220])
            return 1

        failures = 0
        for _, rule in chosen:
            expected = set(rule['examples']['diagnostics'])
            bad = fired.get((rule['id'], 'bad'), set())
            good = fired.get((rule['id'], 'good'), set())
            missing = sorted(expected - bad)
            leaked = sorted(expected & good)
            if missing or leaked:
                failures += 1
                if missing:
                    print(f'FAIL {rule["id"]}: the bad example did not produce {", ".join(missing)} (it produced: {", ".join(sorted(bad)) or "nothing"})')
                if leaked:
                    print(f'FAIL {rule["id"]}: the good example still produces {", ".join(leaked)}')
            else:
                print(f'ok   {rule["id"]}  {rule["name"]}')
        print(f'{len(chosen) - failures} of {len(chosen)} rules verified')
        return 1 if failures else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
