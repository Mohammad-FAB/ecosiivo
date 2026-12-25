#!/usr/bin/python3
"""Restricted SSH entry point. Installs static files and atomically switches releases."""
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path, PurePosixPath

BASE = Path('/var/www/ecosiivo-deploy')
MAX_ARCHIVE = 64 * 1024 * 1024
MAX_FILES = 4096
MAX_EXPANDED = 128 * 1024 * 1024
REQUIRED = ('index.html', 'services.html', 'pricing.html', 'contact.html',
            'service-rental.html', 'content.js', 'page-fragments.js', 'content.css')


def atomic_link(target, name):
    temporary = BASE / ('.' + name + '-' + str(os.getpid()))
    temporary.unlink(missing_ok=True)
    temporary.symlink_to(target)
    os.replace(temporary, BASE / name)


def extract_static(archive, destination):
    count = total = 0
    seen = set()
    with tarfile.open(archive, 'r:gz') as tar:
        for member in tar:
            if member.isdir() and member.name in ('.', './'):
                continue
            relative = PurePosixPath(member.name)
            if (relative.is_absolute() or '..' in relative.parts or
                    not relative.parts or any(p.startswith('.') for p in relative.parts)):
                raise ValueError('Unsafe archive path')
            if not (member.isfile() or member.isdir()):
                raise ValueError('Only regular files and directories are allowed')
            key = str(relative)
            if key in seen:
                raise ValueError('Duplicate archive entry')
            seen.add(key)
            count += 1
            total += member.size
            if count > MAX_FILES or total > MAX_EXPANDED or member.size < 0:
                raise ValueError('Release exceeds size limits')
            target = destination.joinpath(*relative.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                target.chmod(0o755)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                stream = tar.extractfile(member)
                if stream is None:
                    raise ValueError('Unreadable archive entry')
                with stream, target.open('xb') as output:
                    shutil.copyfileobj(stream, output)
                target.chmod(0o644)
    for path in destination.rglob('*'):
        if path.is_dir():
            path.chmod(0o755)
    for name in REQUIRED:
        if not (destination / name).is_file():
            raise ValueError('Release is missing ' + name)


def check_site(release):
    # Retry to accommodate an in-flight request or filesystem cache; no Nginx reload is needed.
    for attempt in range(5):
        try:
            for page in ('index.html', 'service-rental.html', 'content.js'):
                result = subprocess.run([
                    '/usr/bin/curl', '--fail', '--silent', '--show-error',
                    '--noproxy', '*', '--max-time', '10',
                    '--resolve', 'ecosiivo.fi:443:127.0.0.1',
                    'https://ecosiivo.fi/' + page + '?release_check=' + str(time.time_ns()),
                ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                if result.stdout != (release / page).read_bytes():
                    raise ValueError('Served page does not match release')
            return
        except (ValueError, subprocess.SubprocessError):
            if attempt == 4:
                raise RuntimeError('HTTPS smoke check failed; prior release will be restored')
            time.sleep(1)


def activate(release):
    prior = (BASE / 'current').resolve(strict=True)
    atomic_link(release, 'current')
    try:
        check_site(release)
    except Exception:
        atomic_link(prior, 'current')
        raise
    atomic_link(prior, 'previous')


def deploy(commit, source):
    releases = BASE / 'releases'
    incoming = BASE / 'incoming'
    with tempfile.NamedTemporaryFile(dir=incoming, suffix='.tar.gz') as archive:
        length = 0
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                break
            length += len(chunk)
            if length > MAX_ARCHIVE:
                raise ValueError('Archive is too large')
            archive.write(chunk)
        archive.flush()
        release = Path(tempfile.mkdtemp(prefix=commit[:12] + '-', dir=releases))
        try:
            extract_static(archive.name, release)
            release.chmod(0o755)
            activate(release)
        except Exception:
            shutil.rmtree(release)
            raise
    print(json.dumps({'status': 'deployed', 'commit': commit, 'release': str(release)}))


def main():
    if os.geteuid() == 0:
        raise RuntimeError('Run deployments as ecosiivo-deploy, never root')
    command = os.environ.get('SSH_ORIGINAL_COMMAND', '')
    with (BASE / '.deploy.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if command == 'status':
            print(json.dumps({'status': 'connected', 'current': str((BASE / 'current').resolve(strict=True))}))
        elif command == 'rollback':
            release = (BASE / 'previous').resolve(strict=True)
            activate(release)
            print(json.dumps({'status': 'rolled_back', 'release': str(release)}))
        elif re.fullmatch(r'deploy [0-9a-f]{40}', command):
            deploy(command.split()[1], sys.stdin.buffer)
        else:
            raise RuntimeError('Only status, rollback and deploy <commit SHA> are allowed')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('Deployment failed: ' + str(error), file=sys.stderr)
        sys.exit(1)
