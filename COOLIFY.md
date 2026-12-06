# Deploy Clip4U on Coolify

Coolify is a deployment dashboard and reverse proxy; it still runs on your own always-on Linux server. Do not install it just by cloning the `coollabsio/coolify` GitHub repository. Use its official installation guide on a supported server. The stated minimum for Coolify itself is 2 CPU cores, 2 GB RAM and 10 GB free disk; allow additional headroom for video transcoding and storage.

## Before deploying

- A Linux VPS or other always-on host with Coolify installed and a reachable proxy. Allow inbound TCP 80 and 443; protect administrative access.
- A domain/subdomain you control, such as `studio.yourdomain.com`, whose A (and, if used, AAAA) record points to the server running Clip4U. Use a new subdomain; do not change any existing NEMSUPPLAI DNS records.
- This project in a Git repository accessible to Coolify. For a private repo, set up a deploy key or GitHub App in Coolify. Keep `.env` and `data/` out of Git.

## Coolify dashboard setup

1. Create a Project and environment; choose **New → Public Repository** or your connected private Git source. Select the server, repository, and branch.
2. Choose the **Docker Compose** build strategy, with base directory `/` and compose location `/compose.coolify.yaml`. The Dockerfile builds the Python API plus FFmpeg.
3. In Environment Variables, enter `CLIP4U_ADMIN_TOKEN` as a long random secret (generate locally with `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`). Optionally set `OPENAI_API_KEY`; without it the writing roles produce labeled starter templates. Set both as runtime secrets. `OPENAI_MODEL` defaults to `gpt-4.1-mini`.
4. In Domains, **Add domain**, select service `clip4u`, protocol `https`, your subdomain, and internal port `8000`. Redirect HTTP to HTTPS. Coolify handles proxy routing and certificate issuance after DNS resolves.
5. Deploy. Check deployment logs and that the service is healthy. Open `https://your-subdomain/health` to verify the app, then open the dashboard and enter the admin token.
6. Enable the daily autopilot only after checking the first manual brief. Configure the UTC hour; `02:00 UTC` is `10:00` in the Philippines.

The Coolify Compose file uses a persistent Docker volume for `/app/data` (SQLite database and uploaded videos). Configure a backup for the volume. No host port is published; the Coolify proxy routes HTTPS to container port 8000. Avoid running two replicas or workers against this SQLite database. This first version requires the admin token for API calls but does not include multi-user accounts or rate limiting: restrict the dashboard to trusted operators, preferably with an additional access layer/VPN. Do not put the token in a public repository or share it in chat.

## What remains after hosting

The bot can run its daily queue continuously once deployed, but it still requires human draft approval. It creates a script, edit plan and platform captions; it can cut footage you upload. It cannot automatically post to YouTube, Facebook, Instagram or TikTok until their account authorization and publishing adapters are implemented. Do not enter social account passwords into this app.

Official references: https://coolify.io/docs/start-with-self-hosted ; https://coolify.io/docs/applications/builds/docker-compose ; https://coolify.io/docs/core/networking/domains
