# Ecosiivo website

Production: https://ecosiivo.fi
Hosting: existing DigitalOcean Droplet, 159.223.19.125
Website source: `website/` (plain HTML, CSS, JavaScript and images; no build step)

## Deployment setup

See [SETUP.md](SETUP.md) for the one-time Windows key, server account and GitHub secrets setup. The restricted server account and GitHub Secrets have been verified with a successful GitHub-to-server status check. Automatic publishing is enabled by default. Set the Actions repository variable `DEPLOY_ENABLED` to `false` to pause production deployments; remove it or set it to `true` to resume.

Publishing a change to `main` after setup validates the static website, transfers a release through the dedicated restricted SSH account and switches the `current` symlink atomically. HTTPS checks compare the served pages with the uploaded release; failure restores the previous link. No root login or routine Nginx reload is needed for subsequent website updates.

- Deployment account: `ecosiivo-deploy`, with no sudo membership.
- Allowed SSH commands: `status`, `deploy <40-character commit SHA>` and `rollback`.
- Root-owned SSH forced command: `/usr/local/bin/ecosiivo-deploy`.
- Releases and active link: `/var/www/ecosiivo-deploy/`.
- GitHub Actions uses verified host keys and a dedicated private key stored in Actions Secrets.
- The setup is specific to the reviewed `/etc/nginx/conf.d/ecosiivo.conf` with one document root. It preserves current content, TLS certificates and redirect blocks.

## Day-to-day editing

1. Make changes to `website/` on a branch.
2. Run `python3 ops/validate_site.py website` with Python 3 and Node.js installed.
3. Run `python3 -m unittest discover -s tests -v` when changing deployment code.
4. Review and merge to `main` when publication is intended.
5. Check the Actions result and the live page.

Homepage cards and prices also appear in `website/page-fragments.js`. Update their bilingual values along with related detail pages. The quote form prepares an email in the customer's own email application; it has no server-side submission endpoint. Routine site hosting does not depend on ChatGPT.

## Recovery

Run the workflow manually with operation `status` to inspect the active release or `rollback` to switch back to the previous release. Rollback itself checks the served pages. Prior releases are retained; cleanup is a separate maintenance task.

The repository is currently public. Never commit private keys, passwords, customer messages, account exports or server backups. Public website code and images can be stored here. Server account setup and secrets are not completed merely by adding these files.
