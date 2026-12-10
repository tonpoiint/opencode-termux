import json, os, re, subprocess, urllib.request, urllib.error
from pathlib import Path

boot = Path('projects/termux-opencode/bootstrap.sh').read_text()
oc = re.search(r'^OPENCODE_VERSION="([^"]+)"', boot, re.M).group(1)
oc_sha = re.search(r'^OPENCODE_SHA256="([^"]+)"', boot, re.M).group(1)
bun = re.search(r'^BUN_VERSION="([^"]+)"', boot, re.M).group(1)
bun_sha = re.search(r'^BUN_SHA256="([^"]+)"', boot, re.M).group(1)

tag = oc
repo = os.environ['GITHUB_REPOSITORY']

req = urllib.request.Request(
    f'https://api.github.com/repos/{repo}/releases/tags/{tag}',
    headers={
        'Authorization': f"Bearer {os.environ['GH_TOKEN']}",
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'opencode-termux-auto-release',
    },
)
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        existing = json.load(resp)
except urllib.error.HTTPError as e:
    if e.code != 404:
        raise
    existing = None

if existing:
    print(f'Release {tag} already exists: {existing.get("html_url")}')
    raise SystemExit(0)

sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
name = f'OpenCode {tag}'
body = f"""OpenCode {tag} for Termux.

Automated upstream pin bump.

- Bootstrap pins `OPENCODE_VERSION={tag}` with SHA-256 `{oc_sha}` (from the upstream `opencode-linux-arm64.tar.gz` release asset digest).
- Bun pin: `{bun}` with SHA-256 `{bun_sha}` (from the upstream `SHASUMS256.txt`).
- `opencode-termux-update` installs the latest v2 release from GitHub after verifying its SHA-256.

Install by cloning the repo and running the bootstrap:

```bash
git clone https://github.com/{repo}.git
cd opencode-termux
bash projects/termux-opencode/bootstrap.sh
```

Requirements: Termux from F-Droid, Android 7.0+, ARM64 for the OpenCode bootstrap. No root, no proot, no containers.
"""

subprocess.check_call([
    'gh', 'release', 'create', tag,
    '--title', name,
    '--notes', body,
    '--target', sha,
    '--latest',
])
print(f'Created release {tag}')
