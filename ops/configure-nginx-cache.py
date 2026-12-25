#!/usr/bin/env python3
"""One-time root-only Nginx cache policy for the Ecosiivo static website."""
import argparse
import datetime
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
from pathlib import Path

CONFIG = Path("/etc/nginx/conf.d/ecosiivo.conf")
BACKUPS = Path("/root/ecosiivo-backups")
HOST = "ecosiivo.fi"
ROOT = "/var/www/ecosiivo-deploy/current"
PATHS = ("/", "/service-rental.html", "/base.css", "/content.css",
         "/content.js", "/page-fragments.js", "/photos.js", "/airbnb-bedroom.jpg")
MARKER = "# Ecosiivo static cache policy"
DIRECTIVES = (
    MARKER,
    "etag on;",
    "if_modified_since exact;",
    "open_file_cache off;",
    "expires -1;",
)


def proposed_config(text):
    """Change only the block containing the reviewed stable document root."""
    roots = list(re.finditer(r"(?m)^[ \t]*root[ \t]+([^;\n]+);", text))
    if len(roots) != 1 or roots[0].group(1).strip().strip('"') != ROOT:
        raise ValueError(f"Expected exactly one root directive for {ROOT}; review manually")
    root_line = re.search(
        r"(?m)^([ \t]*)root[ \t]+(?:"
        + re.escape(ROOT) + r'|"'
        + re.escape(ROOT) + r'");[ \t]*(?:#[^\n]*)?$',
        text,
    )
    if root_line is None:
        raise ValueError("Unexpected root directive layout; review manually")
    indent = root_line.group(1)
    block = "\n" + "\n".join(indent + line for line in DIRECTIVES)
    if MARKER in text:
        if text.count(MARKER) == 1 and text[root_line.end():].startswith(block):
            # Repeated runs verify the live result without duplicating directives.
            return text
        raise ValueError("Existing managed cache block was modified; review manually")
    uncommented = "\n".join(line.split("#", 1)[0] for line in text.splitlines())
    if re.search(r'(?im)(?:^|[;{}])\s*(?:expires|etag|if_modified_since|open_file_cache)\b'
                 r'|(?:^|[;{}])\s*add_header\s+["\']?cache-control\b', uncommented):
        raise ValueError("Existing explicit cache settings found; review manually")
    return text[:root_line.end()] + block + text[root_line.end():]


def run(*args):
    subprocess.run(args, check=True)


def atomic_write(path, data, original_stat):
    """Preserve the file owner and mode and avoid an incomplete config."""
    fd, filename = tempfile.mkstemp(prefix=".ecosiivo-cache-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchown(stream.fileno(), original_stat.st_uid, original_stat.st_gid)
            os.fchmod(stream.fileno(), stat.S_IMODE(original_stat.st_mode))
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(filename, path)
    finally:
        Path(filename).unlink(missing_ok=True)


def response(path, etag=None):
    cmd = ["curl", "--silent", "--show-error", "--max-time", "10",
           "--noproxy", "*", "--resolve", f"{HOST}:443:127.0.0.1",
           "--dump-header", "-", "--output", "/dev/null"]
    if etag is not None:
        cmd += ["--header", f"If-None-Match: {etag}"]
    raw = subprocess.check_output(cmd + [f"https://{HOST}{path}"], text=True)
    lines = raw.strip().splitlines()
    status = int(lines[0].split()[1])
    headers = {}
    for line in lines[1:]:
        key, sep, value = line.partition(":")
        if sep:
            headers.setdefault(key.lower().strip(), []).append(value.strip())
    return status, headers


def verify_policy():
    for path in PATHS:
        status, headers = response(path)
        etag = headers.get("etag", [""])[0]
        if status != 200 or not etag or not headers.get("last-modified"):
            raise RuntimeError(f"{path}: expected HTTP 200, ETag and Last-Modified")
        conditional_status, conditional_headers = response(path, etag)
        if conditional_status != 304:
            raise RuntimeError(f"{path}: conditional GET returned {conditional_status}, not 304")
        for code, actual_headers in ((status, headers), (conditional_status, conditional_headers)):
            policy = ", ".join(actual_headers.get("cache-control", []))
            if "no-cache" not in [part.strip().lower() for part in policy.split(",")]:
                raise RuntimeError(f"{path}: HTTP {code}: expected Cache-Control: no-cache, got {policy!r}")
            if re.search(r"(?i)\bimmutable\b|\b(?:s-maxage|max-age)\s*=\s*[1-9]", policy):
                raise RuntimeError(f"{path}: HTTP {code}: conflicting cache policy: {policy!r}")
        print(f"PASS {path}: 200 with ETag; conditional GET 304; no-cache")


def verify_after_reload(attempts=10, delay=2):
    """Nginx reload is asynchronous; wait for new workers before rolling back."""
    for attempt in range(1, attempts + 1):
        try:
            verify_policy()
            return
        except (RuntimeError, subprocess.SubprocessError, OSError, ValueError, IndexError) as error:
            if attempt == attempts:
                raise
            print(f"Verification attempt {attempt}/{attempts}: {error}. Retrying in {delay}s.", flush=True)
            time.sleep(delay)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="show prospective config only")
    args = parser.parse_args()
    if os.geteuid() != 0:
        raise SystemExit("Run as root, not as the restricted deployment account.")
    if CONFIG.is_symlink() or not CONFIG.is_file():
        raise SystemExit(f"Unexpected config path: {CONFIG}; review manually.")
    original = CONFIG.read_bytes()
    updated = proposed_config(original.decode("utf-8")).encode("utf-8")
    if args.dry_run:
        print(updated.decode("utf-8"))
        return
    run("nginx", "-t")
    if updated == original:
        verify_policy()
        print("Cache policy is already installed.")
        return
    original_stat = CONFIG.stat()
    BACKUPS.mkdir(mode=0o700, parents=True, exist_ok=True)
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with tempfile.NamedTemporaryFile(prefix=f"nginx-before-cache-{timestamp}-",
                                     suffix=".conf", dir=BACKUPS, delete=False) as backup:
        backup_path = Path(backup.name)
    shutil.copy2(CONFIG, backup_path)
    backup_path.chmod(0o600)
    print(f"Backup: {backup_path}", flush=True)
    try:
        atomic_write(CONFIG, updated, original_stat)
        run("nginx", "-t")
        run("systemctl", "reload", "nginx")
        verify_after_reload()
    except (Exception, KeyboardInterrupt):
        print("Cache change failed; restoring previous config.", flush=True)
        atomic_write(CONFIG, original, original_stat)
        run("nginx", "-t")
        run("systemctl", "reload", "nginx")
        raise
    print("Installed and verified the Ecosiivo Nginx cache policy.")


if __name__ == "__main__":
    main()
