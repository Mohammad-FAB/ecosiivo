# One-time DigitalOcean deployment connection

This setup gives GitHub a restricted website deployment account. It does not grant root access, create a paid cloud resource, or change DNS/email records. Only the initial installation changes the Nginx document root to a stable `current` symlink; it initially points to the exact currently served folder.

## 1. Generate a dedicated key on Windows

In local PowerShell (not the SSH server):

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.ssh" | Out-Null
$deployKey = "$env:USERPROFILE\.ssh\ecosiivo-github-deploy"
if (Test-Path $deployKey) { throw "This key already exists. Stop before overwriting it." }
ssh-keygen -t ed25519 -C "ecosiivo-github-deploy" -f "$deployKey"
```

At the two passphrase prompts, press Enter to leave the passphrase empty for this dedicated automated deployment key. The server limits it to website releases. Two files are created:

- `ecosiivo-github-deploy`: PRIVATE key; keep private and add only to GitHub's secret input.
- `ecosiivo-github-deploy.pub`: PUBLIC key; this is the one to upload to the server.

Upload only the public key using your existing root access:

```powershell
scp "$env:USERPROFILE\.ssh\ecosiivo-github-deploy.pub" root@159.223.19.125:/root/ecosiivo-deploy.pub
```

## 2. Install the restricted server account

Use the exact commit ID supplied with the setup instructions to fetch `ops/setup-server.sh` and `ops/deploy.py` into `/root/ecosiivo-deploy-setup/`. Inspect them, then run:

```bash
bash /root/ecosiivo-deploy-setup/setup-server.sh /root/ecosiivo-deploy.pub
```

This creates `ecosiivo-deploy`, installs its root-owned forced-command entry point, restricts its key, creates release directories, backs up the reviewed Nginx config, and changes only its root to `/var/www/ecosiivo-deploy/current`. Existing website content is preserved through a symlink. A config validation or reload failure restores the previous configuration. It does not modify SSH daemon settings or firewall rules.

Existing SSH `AllowUsers`, `AllowGroups`, `DenyUsers`, Match rules or cloud firewalls can still block the new account/runner. If a connection fails, inspect the specific cause while keeping root access open. Do not broadly enable root/password authentication for this setup.

The installer prints a PUBLIC host key line for `DEPLOY_KNOWN_HOSTS`. Copy the whole line from the trusted server session, not a random network scan. That line is not a private key.

## 3. Add repository secrets

Open https://github.com/Mohammad-FAB/ecosiivo/settings/secrets/actions and add these four repository secrets:

| Name | Value |
| --- | --- |
| `DEPLOY_HOST` | `159.223.19.125` |
| `DEPLOY_USER` | `ecosiivo-deploy` |
| `DEPLOY_SSH_KEY` | Complete PRIVATE key file, including BEGIN/END lines |
| `DEPLOY_KNOWN_HOSTS` | Complete public host key line printed by the server installer |

To copy the PRIVATE key to your clipboard without printing it in the terminal:

```powershell
Get-Content -Raw "$env:USERPROFILE\.ssh\ecosiivo-github-deploy" | Set-Clipboard
```

Paste it directly into GitHub's `DEPLOY_SSH_KEY` secret field. Do not paste it in a chat, source file, issue or screenshot. After saving, clear the clipboard:

```powershell
Set-Clipboard -Value ""
```

## 4. Test the connection and publish

From local PowerShell:

```powershell
ssh -i "$env:USERPROFILE\.ssh\ecosiivo-github-deploy" -o IdentitiesOnly=yes ecosiivo-deploy@159.223.19.125 status
```

It should return JSON with `status: connected`. A normal interactive shell and SCP/SFTP with this key are deliberately unavailable. Only the deployment protocol is permitted. If a host authenticity prompt appears, compare it with the known server identity before accepting.

Go to Actions > Check DigitalOcean connection > Run workflow to test the saved secrets without changing the website. This check has passed for this installation.

Automatic publishing is enabled by default after connection verification. A push to `main` affecting website/deployment files validates and publishes the release; pull requests run checks without production credentials. You can also use Actions > Check and deploy Ecosiivo > Run workflow with `status`, `deploy` or `rollback`.

To pause production deployments, create the Actions repository VARIABLE `DEPLOY_ENABLED` with value `false` at https://github.com/Mohammad-FAB/ecosiivo/settings/variables/actions . Remove the variable or set it to `true` to resume.

If the workflow file cannot be added by the connected GitHub App because workflow-write permissions are missing, the owner must save that exact reviewed file through GitHub's editor or grant the app the required workflow permission. Do not use a personal access token in chat to work around an access rejection.

## One-time browser cache policy

The site uses fixed URLs for HTML, CSS, JavaScript and images. Configure Nginx to require revalidation rather than allowing freshness to be inferred from `Last-Modified`. On the DigitalOcean server, download and inspect `ops/configure-nginx-cache.py` from a reviewed commit, then run as root:

```bash
python3 /root/ecosiivo-deploy-setup/configure-nginx-cache.py --dry-run
python3 /root/ecosiivo-deploy-setup/configure-nginx-cache.py
```

This targets the existing Ecosiivo configuration and stable document root, enables native ETags and exact modification-time checks, disables Nginx's open-file cache, and sets `expires -1` (HTTP `Cache-Control: no-cache`). It preserves existing routes, TLS and security headers. It refuses to overwrite an unexpected root or existing explicit cache rules, backs up the config, runs `nginx -t`, reloads Nginx, and checks representative public files via the local HTTPS origin. It restores the prior config if verification fails.

The restricted GitHub deployment account cannot run this administrator operation. Once installed, routine deployments need no Nginx reload; clients revalidate their saved assets and receive `304` if unchanged. Previously cached files may need a one-time hard refresh if their browser has not contacted the origin yet.

## Maintenance

Keep server updates, certificate renewal and backups active. The deployment account cannot perform those administrator tasks. GitHub-hosted runner usage is subject to the repository account's Actions terms/limits. Keep this dedicated private key in GitHub Secrets and your own secure storage; revoke/rotate its public key entry if access changes.

Official references:
- https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets
- https://man.openbsd.org/sshd
