"""Public inputs for paired repair trials. Reference blobs and scoring code stay with the operator."""
from pathlib import Path

import eval_cross_language as cross
import history_cases
import workflow_cases

CASES = {
    'versions': dict(
        path='scripts/versions.py',
        old='d263288ab981d114bd3c7282d8b533814792d978',
        old_sha='abc4260c62d8f64abf9c5b7513e733396f8889659546747029ddfd6e1e5094bf',
        fixed='324310cc1825f2696cc88ec3adc67925099611a1',
        fixed_sha='d074d82e2342c3daca5ecd2753d2ee2e4767af9242ab1cea1ca71dac8f8cc74b',
        goal='Inspect every direct skills/<skill>/VERSION mirror against the package version and report each drift by relative path in stable order.',
        guard='Strip mirror whitespace. Ignore nested fixtures. Preserve SemVer, JSON authority, npm lock root and pyproject checks. '
              'Malformed JSON metadata shapes must yield a diagnostic, never a traceback from --check. Keep checking other packages.',
        public='public.py', total=12),
    'wait': dict(
        path='src/server/browser-core/wait.mjs',
        old='c7c7a5d12b6ecbba63b9321bc02cae8e01af9fab',
        old_sha='550983423c45d6c9ab3258422594c357e0ae986afa6952d9e0dcaa54a9379c97',
        fixed='5f7411bfd9a0a3f517f54dfbc3aa66ac3b156a1c',
        fixed_sha='33cd2ce738b74e06b7f1b11029f2c6ef771cd8edb2beb41cdf6960dff34e7302',
        goal='Fix handleBrowserWait so compact requests retain structured results and JS timeouts settle before the transport aborts.',
        guard='Keep public output options intact and use full internal results. Reserve 3000 ms beyond the requested page wait, '
              'cap the transport at 120000 ms and shorten the page wait only as needed. Keep existing normalization, '
              'network_idle timing, validation, failure behavior and result metadata.',
        public='public.mjs', total=14),
}

for name, total in (('clip', 20), ('headings', 8)):
    case = cross.CASES[name]
    CASES[name] = dict(case, path=case['target'], public='public.mjs' if name == 'clip' else 'public.py', total=total)

for name, count in dict(versions=7, wait=4, clip=8, headings=4).items():
    CASES[name]['old_pass'] = count

EXTRA = {}
for suite in (history_cases, workflow_cases):
    for name, case in suite.CASES.items():
        if name in CASES:
            raise ValueError('duplicate historical trial name')
        CASES[name] = case
        EXTRA[name] = suite

VERSIONS_PUBLIC = '''import sys
import tempfile
from pathlib import Path
sys.path.insert(0, '.')
from scripts.versions import inspect_package

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "skills/example").mkdir(parents=True)
    (root / "VERSION").write_text("1.0.0")
    (root / "skills/example/VERSION").write_text("1.0.1")
    _, issues = inspect_package(root, dict(path=".", version_source=dict(path="VERSION", format="text")))
    if not any("skills/example/VERSION" in issue for issue in issues):
        raise SystemExit(17)
'''
WAIT_PUBLIC = '''import {handleBrowserWait} from "./src/server/browser-core/wait.mjs";
const reply = await handleBrowserWait({type:"text", text:"ready", output_mode:"compact"});
if (!reply.ok || reply.detail?.text !== "ready") process.exitCode = 17;
'''
EXECUTE = '''export async function handleBrowserExecuteJs(args, options) {
  options.observe?.(args);
  if (options.fail) return {status:"failed", error:"transport unavailable"};
  const result = {status:"passed", type:args.type, elapsed_ms:42, detail:{text:args.text}};
  return {status:"success", js_return:args.output_mode === "full" ? result : "[compact]",
          transport:"fixture", transport_attempts:2, tab_id:7, session_id:8};
}
'''
NETWORK = '''export async function waitForNetworkIdle(args, options) {
  options.observe?.(args);
  return {status:"passed", transport:"fixture", tab_id:7, network_observation_id:"event"};
}
'''


def source(name, version):
    if name in EXTRA:
        return EXTRA[name].source(name, version)
    case = CASES[name]
    prefix = 'packages/browser67/' if name == 'wait' else ''
    path = cross.CASES[name]['path'] if name in cross.CASES else prefix + case['path']
    return cross.historical(path, case[version], case[version + '_sha'])


def inputs(name):
    if name in EXTRA:
        return EXTRA[name].inputs(name)
    case = CASES[name]
    files = {case['path']: source(name, 'old')}
    if name in cross.CASES:
        if name == 'clip':
            files[case['public']] = cross.JS_PUBLIC.encode()
        else:
            files['md_structure.py'] = cross.historical(cross.SUPPORT[0], case['old'], cross.SUPPORT[1])
            files[case['public']] = cross.PY_PUBLIC.encode()
    elif name == 'wait':
        relative = 'src/runtime/config/limits.mjs'
        files[relative] = cross.historical('packages/browser67/' + relative, case['old'],
                                           '432d7b931e182874b7cc1a3fc3bc88cb31ec7029f11e303e7da7946b1d23199d')
        files['src/server/browser-core/execute-js.mjs'] = EXECUTE.encode()
        files['src/browser/network/observation.mjs'] = NETWORK.encode()
        files[case['public']] = WAIT_PUBLIC.encode()
    else:
        files[case['public']] = VERSIONS_PUBLIC.encode()
    return files


def command(name, script):
    if name in ('wait', 'clip'):
        return [cross.runtime('clip'), script]
    return [cross.runtime(name), '-I', '-B', script]


def oracle_bytes(name):
    if name in EXTRA:
        return EXTRA[name].oracle_bytes(name)
    if name == 'clip':
        return cross.JS_SCORE.encode()
    if name == 'headings':
        return cross.PY_SCORE.encode()
    return (Path(__file__).with_name('blind_oracles') / (name + Path(CASES[name]['public']).suffix)).read_bytes()
