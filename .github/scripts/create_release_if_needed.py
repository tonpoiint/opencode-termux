import json, os, re, subprocess, urllib.request, urllib.error
from pathlib import Path

boot = Path('projects/termux-opencode/bootstrap.sh').read_text()
oc = re.search(r'^OPENCODE_VERSION="([^"]+)"', boot, re.M).group(1)
oc_sha = re.search(r'^OPENCODE_SHA256="([^"]+)"', boot, re.M).group(1)
bun = re.search(r'^BUN_VERSION="([^"]+)"', boot, re.M).group(1)
bun_sha = re.search(r'^BUN_SHA256="([^"]+)"', boot, re.M).group(1)

repo = os.environ['GITHUB_REPOSITORY']
base_tag = oc  # keep OpenCode version as the primary release tag


def gh_api(url):
    req = urllib.request.Request(
        url,
        headers={
            'Authorization': f"Bearer {os.environ['GH_TOKEN']}",
            'Accept': 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28',
            'User-Agent': 'opencode-termux-auto-release',
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def release_matches(rel):
    if not rel:
        return False
    body = rel.get('body') or ''
    # Consider up-to-date when both pinned versions and checksums are present.
    return (
        f'OPENCODE_VERSION={oc}' in body
        and f'`{oc_sha}`' in body
        and f'`{bun}`' in body
        and f'`{bun_sha}`' in body
    )


# 1) If the primary OpenCode tag release exists, update it when pins differ (Bun-only bump).
existing = gh_api(f'https://api.github.com/repos/{repo}/releases/tags/{base_tag}')
if release_matches(existing):
    print(f'Release {base_tag} already up to date: {existing.get("html_url")}')
    raise SystemExit(0)

sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
name = f'OpenCode {oc}'
body = f"""OpenCode {oc} for Termux.

Automated upstream pin bump.

- Bootstrap pins `OPENCODE_VERSION={oc}` with SHA-256 `{oc_sha}` (from the upstream `opencode-linux-arm64.tar.gz` release asset digest).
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

if existing:
    # Same OpenCode version, but Bun (or checksum metadata) changed.
    # Update the existing release in place so "Latest" reflects current pins.
    subprocess.check_call([
        'gh', 'release', 'edit', base_tag,
        '--title', name,
        '--notes', body,
        '--latest',
    ])
    print(f'Updated release {base_tag} with current pins')
    raise SystemExit(0)

# 2) No primary release yet (new OpenCode version) -> create it.
#    If the base tag name is somehow taken by a non-matching release, fall back to a unique tag.
tag = base_tag
if gh_api(f'https://api.github.com/repos/{repo}/releases/tags/{tag}') is not None:
    tag = f"{oc}-{bun}"

subprocess.check_call([
    'gh', 'release', 'create', tag,
    '--title', name,
    '--notes', body,
    '--target', sha,
    '--latest',
])
print(f'Created release {tag}')
