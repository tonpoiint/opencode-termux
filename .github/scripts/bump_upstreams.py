import json, os, re, subprocess, sys, urllib.request
from pathlib import Path

root = Path('.')
boot = root / 'projects/termux-opencode/bootstrap.sh'
readme = root / 'projects/termux-opencode/README.md'
s = boot.read_text()
r = readme.read_text()

def get(url):
    req = urllib.request.Request(url, headers={
        'Authorization': f"Bearer {os.environ['GH_TOKEN']}",
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'opencode-termux-auto-update'
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)

def get_text(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'opencode-termux-auto-update'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode()

changed = []
details = []

if os.environ.get('CHECK_OPENCODE', 'true') == 'true':
    rels = get('https://api.github.com/repos/anomalyco/opencode/releases?per_page=100')
    pick = None
    for rel in rels:
        if rel.get('draft') or rel.get('prerelease'):
            continue
        tag = rel.get('tag_name', '')
        if not re.fullmatch(r'v2\.\d+\.\d+', tag):
            continue
        for a in rel.get('assets', []):
            if a.get('name') == 'opencode-linux-arm64.tar.gz':
                pick = (rel, tag, a)
                break
        if pick:
            break
    if not pick:
        print('No OpenCode v2 arm64 release found', file=sys.stderr)
        sys.exit(1)
    rel, tag, asset = pick
    digest = asset.get('digest') or ''
    m = re.fullmatch(r'sha256:([0-9a-f]{64})', digest)
    sha = m.group(1) if m else None
    if not sha:
        sums_asset = next((a for a in rel.get('assets', []) if a.get('name') in ('SHA256SUMS', 'SHA256SUMS.txt')), None)
        if sums_asset:
            sums = get_text(sums_asset['browser_download_url'])
            for line in sums.splitlines():
                parts = line.strip().split()
                if len(parts) >= 2 and parts[-1].endswith('opencode-linux-arm64.tar.gz'):
                    cand = parts[0].removeprefix('sha256:')
                    if re.fullmatch(r'[0-9a-f]{64}', cand):
                        sha = cand
                        break
    if not sha:
        raise SystemExit(f'OpenCode SHA256 not found for {tag} (digest={digest!r})')
    cur = re.search(r'^OPENCODE_VERSION="([^"]+)"', s, re.M).group(1)
    if tag != cur:
        s = re.sub(r'^OPENCODE_VERSION="[^"]+"', f'OPENCODE_VERSION="{tag}"', s, flags=re.M)
        s = re.sub(r'^OPENCODE_SHA256="[^"]+"', f'OPENCODE_SHA256="{sha}"', s, flags=re.M)
        s = re.sub(r'OpenCode v[0-9]+\.[0-9]+\.[0-9]+, asset opencode-linux-arm64\.tar\.gz', f'OpenCode {tag}, asset opencode-linux-arm64.tar.gz', s)
        changed.append(f'opencode {cur} -> {tag}')
        details.append(f'- OpenCode: `{cur}` -> `{tag}` (sha256 `{sha}`)')

if os.environ.get('CHECK_BUN', 'true') == 'true':
    rels = get('https://api.github.com/repos/oven-sh/bun/releases?per_page=20')
    pick = None
    for rel in rels:
        if rel.get('draft') or rel.get('prerelease'):
            continue
        names = {a.get('name') for a in rel.get('assets', [])}
        if 'bun-linux-aarch64.zip' in names and 'SHASUMS256.txt' in names:
            pick = rel
            break
    if not pick:
        raise SystemExit('No Bun release with aarch64 zip + SHASUMS256.txt found')
    tag = pick['tag_name']
    sums_asset = next(a for a in pick['assets'] if a['name'] == 'SHASUMS256.txt')
    sums = get_text(sums_asset['browser_download_url'])
    sha = None
    for line in sums.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and parts[-1].endswith('bun-linux-aarch64.zip'):
            sha = parts[0]
            break
    if not sha or not re.fullmatch(r'[0-9a-f]{64}', sha):
        raise SystemExit(f'Could not find bun-linux-aarch64.zip sha in SHASUMS256.txt for {tag}')
    cur = re.search(r'^BUN_VERSION="([^"]+)"', s, re.M).group(1)
    if tag != cur:
        s = re.sub(r'^BUN_VERSION="[^"]+"', f'BUN_VERSION="{tag}"', s, flags=re.M)
        s = re.sub(r'^BUN_SHA256="[^"]+"', f'BUN_SHA256="{sha}"', s, flags=re.M)
        s = re.sub(r'Bun bun-v[0-9]+\.[0-9]+\.[0-9]+, asset bun-linux-aarch64\.zip', f'Bun {tag}, asset bun-linux-aarch64.zip', s)
        r = re.sub(r'official binary pinned to `bun-v[0-9]+\.[0-9]+\.[0-9]+`', f'official binary pinned to `{tag}`', r)
        changed.append(f'bun {cur} -> {tag}')
        details.append(f'- Bun: `{cur}` -> `{tag}` (sha256 `{sha}`)')

out = Path(os.environ['GITHUB_OUTPUT'])
if not changed:
    print('changed=false')
    with out.open('a') as f:
        f.write('changed=false\n')
    sys.exit(0)

boot.write_text(s)
readme.write_text(r)

slug = '-'.join(changed).replace(' ', '-').replace('.', '-')
slug = re.sub(r'[^a-zA-Z0-9._-]+', '-', slug)[:80]
body = 'Automated upstream version bump.\n\n' + '\n'.join(details) + '\n\nChecksums were read from upstream release metadata (`opencode-linux-arm64.tar.gz` asset digest/SHA256SUMS and Bun `SHASUMS256.txt`).'
with out.open('a') as f:
    f.write('changed=true\n')
    f.write('title=' + 'chore: bump ' + ', '.join(changed) + '\n')
    f.write('branch=auto/bump-' + slug + '\n')
    f.write('body<<EOF\n' + body + '\nEOF\n')
print('changed=true')
