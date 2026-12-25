#!/bin/bash
# One-time root installation. Usage: bash setup-server.sh /root/ecosiivo-deploy.pub
set -euo pipefail

if [[ "$EUID" -ne 0 ]]; then
    echo 'Run this one-time setup as root.' >&2
    exit 1
fi
key_file="${1:?Supply the path to the deployment PUBLIC key}"
script_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
test -f "$script_dir/deploy.py"
test -f "$key_file"
command -v nginx >/dev/null
command -v python3 >/dev/null
command -v curl >/dev/null
/usr/sbin/sshd -t
test -r /etc/ssh/ssh_host_ed25519_key.pub
nginx -t

python3 - "$key_file" <<'PY'
import sys
from pathlib import Path
lines = [line.strip() for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()]
assert len(lines) == 1, 'Provide one PUBLIC key, not a private key.'
assert lines[0].startswith('ssh-ed25519 '), 'Expected an Ed25519 public key.'
assert len(lines[0].split()) >= 2, 'Invalid public key.'
PY
ssh-keygen -lf "$key_file" >/dev/null

config='/etc/nginx/conf.d/ecosiivo.conf'
base='/var/www/ecosiivo-deploy'
account='ecosiivo-deploy'
current_root=$(python3 - "$config" <<'PY'
import re,sys
from pathlib import Path
text=Path(sys.argv[1]).read_text()
roots=re.findall(r'(?m)^\s*root\s+([^;]+);', text)
assert len(roots)==1, 'Expected one website root; configuration needs review.'
root=Path(roots[0]).resolve(strict=True)
assert str(root).startswith('/var/www/'), 'Unexpected document root.'
assert (root/'index.html').is_file(), 'Existing website index is missing.'
print(root)
PY
)

if id "$account" >/dev/null 2>&1; then
    test -f /etc/ecosiivo-deploy-managed || {
        echo 'Account already exists and is not managed by this setup. Stopped.' >&2
        exit 1
    }
else
    useradd --create-home --shell /bin/bash "$account"
    touch /etc/ecosiivo-deploy-managed
    chmod 600 /etc/ecosiivo-deploy-managed
fi

# No sudo membership or broad sudo rule is granted.
install -d -o "$account" -g "$account" -m 755 "$base" "$base/releases"
install -d -o "$account" -g "$account" -m 700 "$base/incoming"
install -m 755 -o root -g root "$script_dir/deploy.py" /usr/local/bin/ecosiivo-deploy

# Keep the SSH authorization file outside the account's write access.
chown root:root "/home/$account"
chmod 755 "/home/$account"
install -d -o root -g root -m 755 "/home/$account/.ssh"
public_key=$(cat "$key_file")
printf 'restrict,command="/usr/local/bin/ecosiivo-deploy" %s\n' "$public_key" > "/home/$account/.ssh/authorized_keys"
chown root:root "/home/$account/.ssh/authorized_keys"
chmod 644 "/home/$account/.ssh/authorized_keys"

if [[ ! -L "$base/current" ]]; then
    test ! -e "$base/current"
    ln -s "$current_root" "$base/current"
    chown -h "$account:$account" "$base/current"
fi

# Check that the actual configured worker can traverse the new document root.
worker=$(awk '$1 == "user" {gsub(";", "", $2); print $2; exit}' /etc/nginx/nginx.conf)
if [[ -n "$worker" ]]; then
    runuser -u "$worker" -- test -r "$base/current/index.html"
fi


install -d -m 700 /root/ecosiivo-backups
backup="/root/ecosiivo-backups/nginx-before-auto-deploy-$(date -u +%Y%m%dT%H%M%SZ).conf"
cp -p "$config" "$backup"
python3 - "$config" "$base/current" <<'PY'
import os,re,sys
from pathlib import Path
config=Path(sys.argv[1]);text=config.read_text()
text,count=re.subn(r'(?m)^(\s*)root\s+[^;]+;',lambda m:m[1]+'root '+sys.argv[2]+';',text)
assert count==1, 'Unexpected number of root directives.'
temporary=config.with_suffix('.conf.tmp')
temporary.write_text(text);temporary.chmod(config.stat().st_mode & 0o777)
os.replace(temporary,config)
PY
if nginx -t && systemctl reload nginx; then
    echo 'Stable deployment path installed. Existing website content is preserved.'
else
    cp -p "$backup" "$config"
    nginx -t && systemctl reload nginx
    echo 'Nginx setup failed; previous configuration restored.' >&2
    exit 1
fi

echo 'DEPLOY_HOST: 159.223.19.125'
echo 'DEPLOY_USER: ecosiivo-deploy'
echo 'DEPLOY_KNOWN_HOSTS (copy the entire next line):'
awk '{print "159.223.19.125 " $1 " " $2}' /etc/ssh/ssh_host_ed25519_key.pub
echo "Nginx backup: $backup"
echo 'Setup installed. Test the dedicated key from Windows before enabling deployment.'
