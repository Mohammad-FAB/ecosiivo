# Ecosiivo development instructions

- This repository is the source for the DigitalOcean-hosted website at https://ecosiivo.fi. Edit `website/`; avoid editing an unrelated Sites copy or re-importing an older ZIP over current work.
- Preserve the approved minimal layout, playful green buttons, restrained Fjord Orange accents and the About Us wording unless the user requests changes.
- All customer-facing changes must work in Finnish and English. Write naturally and clearly, as a local business speaking to a customer.
- Prices and card labels can appear in both HTML detail pages and `website/page-fragments.js`. Update all affected occurrences. Service selection is shared with the contact form.
- Airbnb and moving-cleaning images must stay distinct. The Airbnb page uses `airbnb-bedroom.jpg`.
- Run `python3 ops/validate_site.py website` for site changes. Run `python3 -m unittest discover -s tests -v` and `bash -n ops/setup-server.sh` for deployment changes.
- A push to `main` deploys automatically unless the Actions repository variable `DEPLOY_ENABLED` is `false`. Respect whether the user's request authorizes publication. Use a branch/PR for review-only work.
- Deployment credentials belong only in GitHub Actions Secrets. Never print secret values or commit private keys. The deployment account is `ecosiivo-deploy`; no root credential is required for routine publishing.
- Check the actual workflow outcome and public site after publishing; report a blocker instead of claiming deployment succeeded without evidence.
- The current quote form opens a prepared email in the visitor's email application. Do not describe it as a backend form or claim that a message was received/stored.
- Server OS maintenance, DNS/email administration and certificate renewal are outside the dedicated deployment account's privileges.
