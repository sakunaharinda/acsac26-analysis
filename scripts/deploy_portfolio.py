#!/usr/bin/env python3
"""Deploy only the static Atlas to the existing portfolio's acsac26 directory."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REMOTE = 'https://github.com/sakunaharinda/sakunaharinda.github.io.git'
BRANCH = 'master'
SITE_URL = 'https://sakunah.com/acsac26/'


def git(*args, cwd=None, capture=False):
    result = subprocess.run(['git', *args], cwd=cwd, check=True,
                            text=True, capture_output=capture)
    return result.stdout.strip() if capture else None


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def deploy(publish=False, checkout=None):
    source = ROOT / 'research-atlas/dist'
    required = ['index.html', 'style.css', 'app.js', 'theme.js', 'report.html', 'data/atlas.json']
    for name in required:
        if not (source/name).is_file():
            raise RuntimeError(f'Missing build output: {name}')
    atlas = json.loads((source/'data/atlas.json').read_text())
    if len(atlas['papers']) != 213:
        raise RuntimeError('Unexpected paper count; inspect the build before publication.')
    checkout = Path(checkout).resolve() if checkout else Path(tempfile.mkdtemp(prefix='acsac26-portfolio-'))
    if (checkout/'.git').exists():
        remote = git('remote', 'get-url', 'origin', cwd=checkout, capture=True)
        if remote != REMOTE:
            raise RuntimeError('Refusing to deploy into a checkout with a different origin.')
        if git('status', '--porcelain', cwd=checkout, capture=True):
            raise RuntimeError('Deployment checkout has local changes; use a clean isolated checkout.')
        git('pull', '--ff-only', 'origin', BRANCH, cwd=checkout)
    else:
        if list(checkout.iterdir()):
            raise RuntimeError('Clone destination must be empty.')
        git('clone', '--branch', BRANCH, '--single-branch', REMOTE, str(checkout))
    if (checkout/'CNAME').read_text().strip() != 'sakunah.com':
        raise RuntimeError('Portfolio domain differs from the requested deployment target.')
    target = checkout/'acsac26'
    # Snapshot existing portfolio files. The deployment must affect only acsac26/.
    original = {p.relative_to(checkout).as_posix(): digest(p) for p in checkout.rglob('*')
                if p.is_file() and '.git' not in p.relative_to(checkout).parts
                and 'acsac26' != p.relative_to(checkout).parts[0]}
    if target.exists():
        if not target.is_dir() or target.is_symlink():
            raise RuntimeError('The deployment target must be a normal directory.')
        old_index = target/'index.html'
        if old_index.exists() and 'ACSAC Research Atlas' not in old_index.read_text():
            raise RuntimeError('Existing acsac26/ content is not this app; refusing to replace it.')
    target.mkdir(exist_ok=True)
    expected = {p.relative_to(source) for p in source.rglob('*') if p.is_file()}
    for old in list(target.rglob('*')):
        if old.is_file() and old.relative_to(target) not in expected:
            old.unlink()
    shutil.copytree(source, target, dirs_exist_ok=True)
    for rel, checksum in original.items():
        if not (checkout/rel).is_file() or digest(checkout/rel) != checksum:
            raise RuntimeError(f'Unexpected modification outside acsac26/: {rel}')
    for rel in expected:
        if digest(source/rel) != digest(target/rel):
            raise RuntimeError(f'Deployment copy mismatch: {rel}')
    git('add', '--', 'acsac26', cwd=checkout)
    changed = git('diff', '--cached', '--name-only', cwd=checkout, capture=True).splitlines()
    if any(not p.startswith('acsac26/') for p in changed):
        raise RuntimeError('Staged files extend outside the requested deployment directory.')
    if changed:
        git('commit', '-m', 'Deploy ACSAC 2026 Research Atlas at /acsac26', cwd=checkout)
    commit = git('rev-parse', 'HEAD', cwd=checkout, capture=True)
    if publish:
        git('push', 'origin', f'HEAD:{BRANCH}', cwd=checkout)
    result = {'checkout': str(checkout), 'commit': commit, 'published': publish,
              'changed_files': len(changed), 'url': SITE_URL}
    print(json.dumps(result, indent=2), flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish', action='store_true', help='Push the deployment commit to the portfolio repository.')
    parser.add_argument('--checkout', type=Path, help='Reuse a clean isolated deployment checkout.')
    args = parser.parse_args()
    deploy(args.publish, args.checkout)
