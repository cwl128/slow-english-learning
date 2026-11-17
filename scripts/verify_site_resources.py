"""Verify deployed/static resources against local bytes, without Azure calls."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import ssl
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8010/')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    context = ssl.create_default_context()
    try:
        import certifi
        context = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    paths = {'index.html', 'courses/manifest.json', 'assets/speech/manifest.json'}
    html = (ROOT / 'index.html').read_text()
    paths.update(p.split('?')[0] for p in re.findall(r'(?:src|href)="([^"]+)"', html)
                 if p.startswith(('js/', 'css/', 'assets/')))
    manifest = json.loads((ROOT / 'courses/manifest.json').read_text())
    speech = json.loads((ROOT / 'assets/speech/manifest.json').read_text())
    paths.add(speech['shared'])
    paths.update(speech['courses'].values())
    downloads = {}
    pages = items = 0
    for course in manifest['courses']:
        paths.add(course['data'])
        data = json.loads((ROOT / course['data']).read_text())
        pages += len(data['slides'])
        items += len(data['items'])
        downloads[course['download']] = course['downloadBytes']
        paths.update(image['src'] for slide in data['slides'] for image in slide['images'])
    for path in list(paths):
        if path.startswith('assets/speech/indexes/'):
            index = json.loads((ROOT / path).read_text())
            paths.update(clip['src'] for clip in index['clips'].values())
    expected = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}
    checks = [(p, 'GET') for p in sorted(paths)] + [(p, 'HEAD') for p in sorted(downloads)]

    def verify(check):
        path, method = check
        digest = expected.get(path, str(downloads.get(path)))
        url = args.base_url.rstrip('/') + '/' + urllib.parse.quote(path) + '?verify=' + digest[:16]
        request = urllib.request.Request(url, method=method, headers={'User-Agent': 'EnglishCourseResourceCheck/1.0'})
        try:
            with urllib.request.urlopen(request, context=context, timeout=25) as response:
                if method == 'HEAD':
                    actual = int(response.headers.get('Content-Length', '-1'))
                    assert actual == downloads[path], f'bytes {actual}, expected {downloads[path]}'
                else:
                    actual = hashlib.sha256(response.read()).hexdigest()
                    assert actual == expected[path], 'content hash mismatch'
                return {'path': path, 'method': method, 'ok': response.status == 200}
        except Exception as error:
            return {'path': path, 'method': method, 'ok': False, 'error': str(error)}

    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(verify, checks))
    failures = [row for row in results if not row['ok']]
    report = dict(baseUrl=args.base_url, courses=len(manifest['courses']), pages=pages,
                  practiceItems=items, speechComplete=speech['complete'], speechReady=speech['ready'],
                  resourceChecks=len(results), failures=failures, results=results,
                  limitation='Resource integrity checks do not verify physical loudness, phonemes, or real Azure assessment.')
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'results'}, ensure_ascii=False, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
