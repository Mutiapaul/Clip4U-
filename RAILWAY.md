# Clip4U on Railway

Railway hosts this as **one persistent service**, with a single attached volume for `/app/data`. The Dockerfile binds to Railway's `PORT`, and `/health` checks that SQLite is available. Keep one replica: the app's scheduler and SQLite database currently assume one process.

## Set up

1. Create a Railway account and a project named Clip4U. Connect this project from a GitHub repository containing these files, or deploy this directory with Railway's CLI. Do not upload `.env` or `data/` to Git.
2. Before the first deployment, set `CLIP4U_ADMIN_TOKEN` to a long random value generated locally with `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`. Set `CLIP4U_DATA_DIR=/app/data`. Add `OPENAI_API_KEY` only if you want AI-written drafts; ChatGPT Plus does not supply API credits.
3. Add a Railway **volume**, mounted at `/app/data`, and set **one replica**. Enable a backup schedule for that volume. This preserves SQLite, uploads, and rendered videos across deployments.
4. Deploy using the root `Dockerfile`. Under service settings set Healthcheck Path to `/health` and Restart Policy to **Always**. Do not configure the service as a Railway Cron Job: this app is a long-running server with an internal daily scheduler.
5. Generate a Railway domain and test `https://<generated-host>/health`. Open the dashboard and enter your admin token. Create one brief and check its review queue before enabling daily autopilot.
6. Optional custom domain: add a new Clip4U subdomain in Railway's Public Networking settings. Add the exact CNAME and TXT records Railway provides at your DNS host, then verify HTTPS. Do not change the existing NEMSUPPLAI DNS records.

**Account handoff:** The project owner must connect their Railway account and accept any required billing. Social platforms require separate account authorization. Never paste passwords, API keys, or OAuth tokens into chat.

**Current functionality:** draft and edit content, platform captions, a review queue, original-footage upload, vertical clip render, and an approved export package. It does **not** publish posts to social platforms automatically. That requires the official account connections and posting adapters in a later build.

Official documentation: https://docs.railway.com/build-deploy ; https://docs.railway.com/volumes ; https://docs.railway.com/networking/domains/working-with-domains
