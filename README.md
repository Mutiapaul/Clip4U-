# Clip4U Movie Studio — first working version

The dashboard now starts original AI movie projects. See `MOVIE.md` for reference analysis, story and scene prompts, scene upload, and silent review-cut assembly.

For managed Railway hosting, follow `RAILWAY.md`. For your own Coolify server, follow `COOLIFY.md` and deploy using `compose.coolify.yaml`.

An always-on production studio for Clip4U, with a coordinator and specialist movie roles: Reference Analyst, Story Writer, Visual Director, Editor, Distributor and Reviewer. It queues movie briefs, prepares original stories and scene prompts, drafts platform captions, assembles uploaded scene clips into a silent review cut, and exports an approved production package. The activity log shows each role's work.

**Current boundary:** This version does not post to social accounts or generate finished video footage from text. The assembled review cut comes from original clips you upload. Without an OpenAI API key, it creates clearly labeled starter templates rather than AI-written stories or visual reference analysis. Add licensed sound in a video editor before publishing.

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
