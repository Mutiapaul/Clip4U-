# Clip4U — Educational Cartoon Stories

The active pilot is **The Idea Before Sleep**, an original 40-second illustrated retelling of the metal-ball sleep-onset anecdote. Its eight scenes move from a problem to an unusual method, a falling-ball wake-up, a written idea, and a researched takeaway. The reference supplies the educational story format and pacing; this project uses its own script, voice, character design and sound.

Watch the [40-second educational cartoon review cut](https://clip4u-studio-production.up.railway.app/static/idea-before-sleep.mp4). It includes an original narrator, a speaking character, timed mouth cues, scene-specific actions and synthesized sound. It is an early draft, not a polished final post.

The prior silent text-card preview is retired from the main dashboard. Legacy creator drafts and tools remain in source for existing jobs, but are not the current pilot. No paid video-generation key is configured. The live studio still requires its admin token for job management, and nothing is automatically published to social platforms.

## CPU revision loop

The studio has a **Revise the pilot** action. It renders up to three original stick-cartoon passes with progressively more camera cuts, checks the eight-scene story, eight original voiced lines and mouth cues, video/audio format, duration, and measured shot movement. A report and video are stored on the mounted data volume. A failed mechanical check triggers another pass. The loop stops after three tries rather than running forever. It does not call a paid video API.

Motion is only a technical proxy. Passing these checks does **not** certify story clarity, animation polish, resemblance to a reference, or platform readiness. The resulting status is `creative_review` or `needs_revision`; neither publishes. Clip4U has no connected social publishing credentials yet. The user can review the cut in the dashboard, and posting integration can be enabled only after platform accounts are connected and the creative quality gate is solved.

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
# Reference-guided educational pilot (revision 2)

The supplied educational cartoon was inspected at 2 fps for color, darkness, frame changes and shot pacing. `app/production/reference_profile.json` stores those measurements and editorial observations without bundling the source video. `idea_episode.py` now uses alternating wide and close shots, a warm spotlight, face detail, explanatory cutaways and progressive lower-third captions. The free CPU renderer remains stylized 2D; it does not reproduce the source's dimensional character animation. `quality_loop.py` performs at most three measurable render passes and always requires creative review. No social account is connected for automatic posting.

Four later 30 fps examples established the adjacent-frame baseline. The earlier Clip4U cut had 87% nearly unchanged consecutive frames in a 30-second sample. The renderer now draws every frame at 30 fps with continuous subpixel camera paths, small character gestures and short scene dissolves. QA reports near-static and hard-cut fractions as regression guards; these numbers are not a substitute for judging the look, story or acting. Keep the 9:16 frame and leave social publishing blocked until the owner accepts the actual video.

The review criteria and reference measurements live in [docs/QUALITY_STANDARD.md](docs/QUALITY_STANDARD.md). The goal is progressively better original animation; passing the current mechanical thresholds is only the entry point for visual review.


## Topic to narrated storyboard

`POST /api/narrated` (admin-token authentication) accepts `topic` and optional `script` (exactly four paragraphs). It queues a real CPU-rendered, 720x1280, 30 fps H.264/AAC MP4. The existing worker logs narration/render progress and marks the result `video_review`; the dashboard offers preview/download. Restarted work requeues, and failures offer manual retry. No OpenAI/Fal call is made by this route.

Built-in scripts: apple browning, honesty, helping others, and practice. Topic matching selects a reviewed script, not a new open-ended AI composition. Apple reuses the approved four illustrations and existing narration (~38.5 seconds). Fictional moral stories use reusable illustrated character/market assets and Edge TTS. Custom topics require a supplied four-paragraph narration and use the same host artwork. Duration follows the voice, so other stories are not exactly 38 seconds. This is an illustrated narrated storyboard, not full animation or newly generated artwork per topic.

Edge TTS requires network access and can fail or change availability. Failures stop the job with a clear message; there is no silent substitution or paid fallback. Railway compute/storage still follows the user's plan. Publishing is separate and remains blocked until platform connections and review. Outputs are held under CLIP4U_DATA_DIR; use persistent storage to retain jobs/videos across redeployments.
