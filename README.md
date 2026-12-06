# Clip4U Community Content Studio

Clip4U now starts with original practical posts for Filipino creators and small businesses. Four ready topics include a hook, three actionable steps, an example, a specific audience question, and captions for YouTube, Facebook, Instagram and TikTok. The dashboard renders a 25-second silent vertical text-card preview with FFmpeg on its existing CPU host. This preview does not call a paid video API. Add your own demonstration, voice or licensed audio and review it before publishing.

Open the [live studio](https://clip4u-studio-production.up.railway.app/) and connect with the existing admin token. Click **Make first post**, wait for **review**, then **Render preview**, **Watch**, and **Download MP4**. Daily community ideas can be enabled from the schedule panel. The first four topics rotate; they are curated drafts, not evidence of tested tools or automatic trend research.

Existing movie projects remain in storage, but they are no longer the primary dashboard flow. The legacy movie generation endpoint remains disabled unless a paid provider key and explicit budget are configured. Publishing to social platforms is manual.

## Quick start with Docker

1. Copy `.env.example` to `.env`.
2. Generate a random token: `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`. Set `CLIP4U_ADMIN_TOKEN` in `.env` to the output.
3. Optional: add `OPENAI_API_KEY` for the specialist writing roles. API billing is separate from a ChatGPT subscription.
4. Run `docker compose up -d --build`.
5. Visit `http://localhost:8000`, paste the admin token, create a brief, then review the draft and upload footage.

`docker compose logs -f` shows server errors. `docker compose down` stops the app. SQLite and video files live in `./data` and persist across container restarts. Back up this directory regularly. The server is bound to localhost; use an authenticated HTTPS reverse proxy or VPN if accessing it remotely. Do not expose port 8000 publicly.

## Local development

Install Python 3.12+, FFmpeg, and the dependencies in `requirements.txt`. Set `CLIP4U_ADMIN_TOKEN` in your shell, then run `uvicorn app.main:app --host 127.0.0.1 --port 8000`. Run a single worker process. The daily scheduler uses UTC; 02:00 UTC corresponds to 10:00 AM in the Philippines. Set the daily autopilot toggle in the dashboard. Keep the host running to operate continuously.

## Workflow

1. Give the team a content topic and angle, or enable one daily rotating brief.
2. Researcher prepares a verification checklist; Writer drafts a short script; Editor writes a shot list; Distributor adapts captions for four platforms.
3. Reviewer marks the draft for your fact, footage, and rights review. Edit the script and captions in the dashboard before approval.
4. Upload original footage, render up to a 180-second vertical clip, and approve the posting package.
5. Download the video and posting package, then publish from the native platform apps.

The token is required for every API call; the dashboard keeps it only in the current browser tab. Video uploads are limited to 250 MB. This is an MVP: use a private host, a dedicated operator, and secure backups before treating it as a production service.

## Next integrations

Connect each brand account through its official authorization flow, store credentials encrypted, submit to the platforms' app reviews as needed, and add per-platform upload adapters with delivery logs. In particular, the YouTube channel is `@Clip4ustudios`; the Facebook Page is Clip4U. Instagram requires an eligible professional account for publishing API access. TikTok public posting through the Content Posting API requires its review process. Never share account passwords with this app.

Munder Difflin inspired the named-agent roles and shared activity log. This project is its own small server service; no Munder Difflin code is included.
