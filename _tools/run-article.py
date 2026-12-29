#!/usr/bin/env python3
"""Run the transforms in an article and compare each output with the article's target.

usage: run-article.py <post.md> [jslt jq dataweave jsonata jolt]
Needs macOS on arm64, a JDK 17+, node and jq. Downloads are pinned by SHA-256; transforms run without network.
"""
import hashlib, json, re, shutil, subprocess, sys, tempfile, urllib.request
from pathlib import Path

CACHE = Path.home() / '.cache/run-article'
MAVEN = 'https://repo1.maven.org/maven2/com/'

def maven(path, sha): return MAVEN + path, sha

JACKSON = [
    maven('fasterxml/jackson/core/jackson-databind/2.21.8/jackson-databind-2.21.8.jar', 'ad77f2285717e2f34c319d988b7c85783a47d0b33f33a501d1fcbf196e61bbaa'),
    maven('fasterxml/jackson/core/jackson-core/2.21.8/jackson-core-2.21.8.jar', '604ef7765013daf5cde192e40bc4c8412c4ca93f4aaf7bf8e9a62fad1e1026bb'),
    maven('fasterxml/jackson/core/jackson-annotations/2.21/jackson-annotations-2.21.jar', '53ca085f4a150f703f49e1aabd935bd03b43e1ea3d55d135438292af22cef56b'),
]
JACKSON3 = [
    ('https://repo1.maven.org/maven2/tools/jackson/core/jackson-databind/3.3.0/jackson-databind-3.3.0.jar', '856b7348bd08efe5791cf617cc3bed21f5f4a02569507c61e946666d13c33ba4'),
    ('https://repo1.maven.org/maven2/tools/jackson/core/jackson-core/3.3.0/jackson-core-3.3.0.jar', '1496eda4c353276416bd4f672fb3f98be95fb4c86707e8ffcebe04425d63aa63'),
    maven('fasterxml/jackson/core/jackson-annotations/2.22/jackson-annotations-2.22.jar', '21ddb598807d3a51a876704eb979d9296e1c6a6f47ab1826ff88c6d6a127a2d0'),
]
PINS = {
    'jslt': JACKSON3 + [maven('schibsted/spt/data/jslt/0.2.0/jslt-0.2.0.jar', '20e9bf3d34750ed0f1ab65c54df3ee075535d313f54453e0314a09b77b270e2f')],
    'jq': [],
    'dataweave': [('https://github.com/mulesoft/data-weave-cli/releases/download/v2.12.3/dw-cli-2.12.3-macos-arm64.zip', 'a75acfaf8947df06b33bef2a2039758c54fa24e88b30ca331afc5d21a64facce')],
    'jsonata': [('https://registry.npmjs.org/jsonata/-/jsonata-2.3.3.tgz', 'e345f9394932465ca6b13d41c7f6e890b9d680f4968aab8e4ae1b5c5fe5c6dd0')],
    'jolt': JACKSON + [
        maven('bazaarvoice/jolt/jolt-core/0.1.8/jolt-core-0.1.8.jar', '74e9f591bd8de3ff1cd943ddeef684f2a4be86a242cf7987a241a5b7cdba0cde'),
        maven('bazaarvoice/jolt/json-utils/0.1.8/json-utils-0.1.8.jar', '0d86d4e3370f99342ac9cb009a9efdb1a2fa2543811057e511c6b8b21170c11d'),
    ],
}
# the sentence that introduces each code block in the article
LEADS = {'input': 'this payload:', 'expected': 'something different:', 'jslt': 'JSLT transform is', 'jq': 'In jq:',
         'dataweave': 'In DataWeave:', 'jsonata': 'In JSONata:', 'jolt': 'In JOLT'}

JSLT_JAVA = '''
import com.schibsted.spt.data.jslt.Parser;
import tools.jackson.databind.ObjectMapper;
public class Run {
  public static void main(String[] args) throws Exception {
    var in = new ObjectMapper().readTree(new java.io.File("input"));
    System.out.println(Parser.compile(new java.io.File("jslt")).apply(in));
  }
}
'''
JOLT_JAVA = '''
import com.bazaarvoice.jolt.*;
public class Run {
  public static void main(String[] args) {
    var out = Chainr.fromSpec(JsonUtils.filepathToList("jolt")).transform(JsonUtils.filepathToObject("input"));
    System.out.println(JsonUtils.toJsonString(out));
  }
}
'''
JSONATA_JS = '''
const fs = require('fs'), jsonata = require('./package/jsonata.js');
const read = f => fs.readFileSync(f, 'utf8');
jsonata(read('jsonata')).evaluate(JSON.parse(read('input'))).then(r => console.log(JSON.stringify(r)));
'''

def fetch(url, sha):
    file = CACHE / url.rsplit('/', 1)[1]
    if not file.exists():
        print('downloading', url)
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, file)
    if hashlib.sha256(file.read_bytes()).hexdigest() != sha:
        sys.exit(f'checksum mismatch: {file}')
    return file

def blocks(markdown):
    parts = re.split(r'^```.*$', markdown, flags=re.M)
    found = {}
    for prose, code in zip(parts[0::2], parts[1::2]):
        lead = (prose.strip().splitlines() or [''])[-1]
        name = next((n for n, text in LEADS.items() if text in lead), None)
        if name: found[name] = code.strip()
        else: print('not runnable, skipped:', code.strip().splitlines()[0])
    return found

def sandboxed(command, work):
    profile = ('(version 1)(allow default)(deny network*)(deny file-read* (subpath "/Users"))'
               f'(deny file-write*)(allow file-write* (subpath "{work}") (literal "/dev/null"))')
    env = {'HOME': str(work), 'DW_HOME': str(work / '.dw'), 'PATH': '/usr/bin:/bin'}
    run = subprocess.run(['sandbox-exec', '-p', profile, *command], cwd=work, env=env, capture_output=True, text=True)
    if run.returncode: raise RuntimeError(run.stderr.strip())
    return json.loads(run.stdout)

def command(tool, work, code):
    files = [fetch(*pin) for pin in PINS[tool]]
    for file in files: shutil.copy(file, work)
    if tool == 'jq':
        return [shutil.which('jq'), '-f', 'jq', 'input']
    if tool == 'jsonata':
        subprocess.run(['tar', '-xzf', files[0].name], cwd=work, check=True)
        (work / 'run.js').write_text(JSONATA_JS)
        return [shutil.which('node'), 'run.js']
    if tool == 'dataweave':
        subprocess.run(['unzip', '-qo', files[0].name], cwd=work, check=True)
        (work / '.dw').mkdir()
        shutil.copy(work / 'input', work / 'input.json')  # dw picks the reader by file extension
        return [str(next(work.glob('**/bin/dw'))), 'run', '-i', 'payload=input.json', code]
    java = subprocess.check_output(['/usr/libexec/java_home', '-v', '17+'], text=True).strip() + '/bin/java'
    (work / 'Run.java').write_text(JSLT_JAVA if tool == 'jslt' else JOLT_JAVA)
    return [java, '-cp', ':'.join(f.name for f in files), 'Run.java']

def target(tool, article):
    expected = json.loads(article['expected'])
    if tool != 'jolt': return expected
    # JOLT cannot multiply, so the article's spec keeps the price and has no totals
    del expected['total']
    expected['lines'] = [{'sku': i['sku'], 'quantity': i['qty'], 'price': i['price']}
                         for i in json.loads(article['input'])['items']]
    return expected

def main(post, *tools):
    article = blocks(Path(post).read_text())
    failed = False
    for tool in tools or PINS:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            try:
                for name, code in article.items(): (work / name).write_text(code)
                output = sandboxed(command(tool, work, article[tool]), work)
                ok = output == target(tool, article)
                print(f'{tool}: ok' if ok else f'{tool}: DIFFERS {json.dumps(output)}')
            except Exception as error:
                ok = False
                print(f'{tool}: FAILED {error!r}')
            failed |= not ok
    sys.exit(failed)

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(*sys.argv[1:])
