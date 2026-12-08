import asyncio
import base64
import json
import os
import secrets
import sqlite3
import subprocess
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.educational_pilot import TITLE as PILOT_TITLE, pilot_package
from app import video_provider, community_content
from app.production import narrated
from app.production.quality_loop import revise as revise_pilot

BASE = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get('CLIP4U_DATA_DIR', str(BASE / 'data')))
DATA.mkdir(parents=True, exist_ok=True)
(DATA / 'media').mkdir(exist_ok=True)
DB = DATA / 'clip4u.sqlite3'
TOKEN = os.environ.get('CLIP4U_ADMIN_TOKEN', '')
if len(TOKEN) < 24:
    raise RuntimeError('Set CLIP4U_ADMIN_TOKEN to a random string of at least 24 characters')
PILLARS = community_content.TOPICS
PLATFORMS = ['youtube', 'facebook', 'instagram', 'tiktok']


def now():
    return datetime.now(timezone.utc).isoformat()


def connect():
    c = sqlite3.connect(DB, timeout=20)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL')
    c.execute('PRAGMA busy_timeout=20000')
    return c


def initialize():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS jobs (
          id TEXT PRIMARY KEY, topic TEXT NOT NULL, angle TEXT NOT NULL DEFAULT '',
          status TEXT NOT NULL, created_at TEXT NOT NULL, due_at TEXT NOT NULL,
          updated_at TEXT NOT NULL, draft TEXT, error TEXT, media TEXT,
          approved_at TEXT, source TEXT NOT NULL DEFAULT 'manual'
        );
        CREATE TABLE IF NOT EXISTS events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, agent TEXT NOT NULL,
          message TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS generation_scenes (
          job_id TEXT NOT NULL, number INTEGER NOT NULL, status TEXT NOT NULL,
          request_id TEXT, status_url TEXT, response_url TEXT, duration INTEGER NOT NULL,
          prompt TEXT NOT NULL, error TEXT, PRIMARY KEY(job_id, number)
        );
        CREATE TABLE IF NOT EXISTS production_runs (
          id TEXT PRIMARY KEY, status TEXT NOT NULL, created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL, report TEXT, error TEXT
        );
        ''')
        c.execute("INSERT OR IGNORE INTO settings VALUES ('autopilot', 'false')")
        c.execute("INSERT OR IGNORE INTO settings VALUES ('daily_hour_utc', '2')")
        c.execute("INSERT OR IGNORE INTO settings VALUES ('last_day', '')")
        # Kick off one bounded, free CPU revision run after first deployment.
        c.execute("INSERT OR IGNORE INTO production_runs(id,status,created_at,updated_at) VALUES(?,?,?,?)",
                  ('idea-pilot-v1','queued',now(),now()))
        run_columns = {r['name'] for r in c.execute('PRAGMA table_info(production_runs)')}
        if 'reference_file' not in run_columns:
            c.execute('ALTER TABLE production_runs ADD COLUMN reference_file TEXT')
        columns = {r['name'] for r in c.execute('PRAGMA table_info(jobs)')}
        for name, definition in [('kind', "TEXT NOT NULL DEFAULT 'creator'"),
                                 ('reference_notes', "TEXT NOT NULL DEFAULT ''"),
                                 ('reference_file', 'TEXT')]:
            if name not in columns:
                c.execute(f'ALTER TABLE jobs ADD COLUMN {name} {definition}')


def log(job_id, agent, message):
    with connect() as c:
        c.execute('INSERT INTO events(job_id,agent,message,created_at) VALUES(?,?,?,?)',
                  (job_id, agent, message, now()))


def one(job_id):
    with connect() as c:
        row = c.execute('SELECT * FROM jobs WHERE id=?', (job_id,)).fetchone()
    if not row:
        raise HTTPException(404, 'Job not found')
    result = dict(row)
    result['draft'] = json.loads(result['draft']) if result['draft'] else None
    return result


def settings():
    with connect() as c:
        return {r['key']: r['value'] for r in c.execute('SELECT * FROM settings')}


def set_setting(key, value):
    with connect() as c:
        c.execute('INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, value))


def require_token(x_admin_token: str = Header(default='')):
    if not secrets.compare_digest(x_admin_token, TOKEN):
        raise HTTPException(401, 'Invalid admin token')


class NewJob(BaseModel):
    topic: str = Field(min_length=3, max_length=240)
    angle: str = Field(default='', max_length=500)
    due_at: datetime | None = None
    kind: str = Field(default='creator', pattern='^(movie|creator)$')
    reference_notes: str = Field(default='', max_length=2000)


class Autopilot(BaseModel):
    enabled: bool
    daily_hour_utc: int = Field(ge=0, le=23)


class ClipSpec(BaseModel):
    start_seconds: float = Field(ge=0)
    duration_seconds: float = Field(gt=0, le=180)


class DraftEdit(BaseModel):
    research: str = Field(min_length=1, max_length=12000)
    script: str = Field(min_length=1, max_length=12000)
    edit_plan: str = Field(min_length=1, max_length=12000)
    distribution: str = Field(min_length=1, max_length=12000)
    scene_prompts: str | None = Field(default=None, max_length=18000)


def create_job(topic, angle='', due_at=None, source='manual', kind='creator', reference_notes=''):
    job_id = uuid.uuid4().hex
    at = (due_at or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
    with connect() as c:
        status = 'awaiting_reference' if kind == 'movie' and not reference_notes else 'queued'
        c.execute('INSERT INTO jobs(id,topic,angle,status,created_at,due_at,updated_at,source,kind,reference_notes) VALUES(?,?,?,?,?,?,?,?,?,?)',
                  (job_id, topic, angle, status, now(), at, now(), source, kind, reference_notes))
    log(job_id, 'Coordinator', 'Awaiting reference clip or description' if status == 'awaiting_reference' else 'Queued content brief')
    return one(job_id)


def model_text(system, user):
    key = os.environ.get('OPENAI_API_KEY', '')
    if not key:
        return None
    payload = json.dumps({'model': os.environ.get('OPENAI_MODEL', 'gpt-4.1-mini'),
                          'instructions': system, 'input': user, 'max_output_tokens': 1600}).encode()
    req = Request('https://api.openai.com/v1/responses', data=payload,
                  headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    with urlopen(req, timeout=90) as response:
        result = json.load(response)
    chunks = [item.get('text', '') for output in result.get('output', [])
              for item in output.get('content', []) if item.get('type') == 'output_text']
    return '\n'.join(chunks).strip()


def analyze_reference(job):
    notes = job['reference_notes'] or ''
    filename = job['reference_file']
    if not filename:
        return notes or 'No reference clip provided. Develop an original concept.'
    path = DATA / 'media' / filename
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                            '-of', 'default=noprint_wrappers=1:nokey=1', str(path)],
                           capture_output=True, text=True, timeout=20)
    try:
        duration = float(probe.stdout.strip())
    except ValueError:
        duration = 0
    offsets = [duration * (i + 0.5) / 12 for i in range(12)] if duration > 0 else [0, 2, 5]
    frames = []
    for offset in offsets:
        run = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-ss', f'{offset:.2f}',
                              '-i', str(path), '-frames:v', '1', '-vf',
                              'scale=360:-2', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-'],
                             capture_output=True, timeout=20)
        if run.returncode == 0 and run.stdout:
            frames.append(run.stdout)
    if not frames:
        return 'Reference clip was uploaded, but frames could not be extracted. ' + notes
    if not os.environ.get('OPENAI_API_KEY'):
        return f'Reference clip uploaded ({len(frames)} frames sampled across {duration:.1f} seconds). Visual analysis needs OPENAI_API_KEY. Owner notes: {notes or "[Describe its pacing, camera style and mood.]"}'
    content = [{'type': 'input_text', 'text':
                'These frames are sampled from the beginning through the end of a reference video. Analyze only transferable filmmaking techniques: scene rhythm, composition, lighting, color, transitions and mood. Still frames cannot reveal precise cut timing or audio. Do not copy characters, dialogue, recognizable sets, story or distinctive shots. Owner notes: ' + notes}]
    content.extend({'type': 'input_image', 'image_url': 'data:image/jpeg;base64,' + base64.b64encode(frame).decode(), 'detail': 'low'} for frame in frames)
    payload = json.dumps({'model': os.environ.get('OPENAI_MODEL', 'gpt-4.1-mini'),
                          'input': [{'role': 'user', 'content': content}],
                          'max_output_tokens': 900}).encode()
    req = Request('https://api.openai.com/v1/responses', data=payload,
                  headers={'Authorization': 'Bearer ' + os.environ['OPENAI_API_KEY'], 'Content-Type': 'application/json'})
    with urlopen(req, timeout=90) as response:
        result = json.load(response)
    return '\n'.join(item.get('text', '') for output in result.get('output', [])
                     for item in output.get('content', []) if item.get('type') == 'output_text').strip()


def agent_call(role, instruction, brief, fallback, job_id):
    log(job_id, role, 'Started')
    try:
        answer = model_text(instruction, brief)
        value = answer or fallback
        log(job_id, role, 'Completed with AI' if answer else 'Completed with starter template; connect OPENAI_API_KEY for generated copy')
        return value
    except Exception as exc:
        log(job_id, role, 'AI request failed: ' + str(exc)[:180])
        raise


def build_draft(job):
    if job['kind'] == 'movie':
        return build_movie_draft(job)
    topic, angle, jid = job['topic'], job['angle'], job['id']
    if topic in community_content.POSTS:
        log(jid, 'Researcher', 'Prepared practical advice; no unsupported performance claims')
        log(jid, 'Writer', 'Wrote original hook, steps, example and discussion question')
        log(jid, 'Editor', 'Prepared five mobile-friendly text cards for silent review video')
        log(jid, 'Distributor', 'Adapted captions for four platforms')
        log(jid, 'Reviewer', 'Ready for owner review; publishing remains manual')
        return community_content.package(topic)
    brief = f'Clip4U makes original, useful demonstrations of creator tools. Topic: {topic}. Angle: {angle}. Audience: social media creators. Never claim you tested a product without evidence. No fabricated metrics, links, or endorsements.'
    research = agent_call('Researcher', 'Create a concise research checklist and 3 practical questions to verify before filming. State that facts need human verification. Do not claim web access.', brief,
                          f'Research checklist: verify what {topic} actually does; test it yourself; capture the screen and record results; verify terms and permissions. Questions: Who benefits? What failed? What changed?', jid)
    script = agent_call('Writer', 'Draft a 45-60 second original video script for Clip4U. Include hook, demonstration steps, honest result, and call to action. Mark any unknown results as placeholders. Plain text.', brief + '\nResearch notes:\n' + research,
                        f'Hook: Can {topic} save creators time?\nDemo: Show your own screen recording and explain the workflow step by step.\nResult: [Add your real test result here.]\nCTA: Follow Clip4U for tested creator workflows.', jid)
    edit = agent_call('Editor', 'Give a short actionable shot list for a vertical 9:16 short. Use creator-owned footage and licensed audio only. Mark unfilmed material as needed.', brief + '\nScript:\n' + script,
                      '9:16 shot list: 0-3s hook on screen; 3-15s problem; 15-40s owned screen recording; 40-55s real result; 55-60s CTA. Add readable captions. Capture original footage first.', jid)
    distribution = agent_call('Distributor', 'Provide four concise platform-specific captions labeled YouTube, Facebook, Instagram, TikTok, plus a searchable title. Do not imply automatic publishing or guarantee reach.', brief + '\nScript:\n' + script,
                              f'Title: We tested {topic} | Clip4U\nYouTube: See how {topic} fits a creator workflow. #Clip4U #CreatorTools\nFacebook: An honest look at {topic}. What should we test next?\nInstagram: Creator workflow: {topic}. Save this for your next edit.\nTikTok: Would you try {topic}? Here is our test workflow.', jid)
    log(jid, 'Reviewer', 'Draft ready for human fact check, footage check, rights check, and approval')
    return {'mode': 'ai' if os.environ.get('OPENAI_API_KEY') else 'starter_templates',
            'research': research, 'script': script, 'edit_plan': edit,
            'distribution': distribution, 'platforms': PLATFORMS,
            'review_checklist': ['Verify facts and real test results', 'Add creator-owned footage',
                                 'Confirm media/music rights', 'Review all four captions']}


def build_movie_draft(job):
    topic, angle, jid = job['topic'], job['angle'], job['id']
    if topic == PILOT_TITLE and not job['reference_file']:
        log(jid, 'Story Team', 'Loaded original educational cartoon pilot on the sleep-onset anecdote')
        return pilot_package()
    log(jid, 'Reference Analyst', 'Analyzing transferable visual techniques from reference')
    reference = analyze_reference(job)
    brief = (f'Clip4U is creating a NEW original educational cartoon explainer. Premise: {topic}. Direction: {angle}. '
             f'Reference technique notes: {reference}. Use only general filmmaking techniques; invent new characters, setting, plot, dialogue, and shot composition. '
             'Tell a fact-checked story with a surprising hook, visual explanation and clear takeaway. '
             'Target 35-45 seconds, eight short scenes, 9:16. No copyrighted characters, famous faces, cloned voices or reference footage in the final export.')
    story = agent_call('Story Writer', 'Write an original short film with a beginning, turn and satisfying end. Include voiceover or dialogue and six numbered scenes of roughly 8 seconds each. Keep character details consistent.', brief,
                       f'Title: {topic}\nScene 1: [Establish a new character and setting.]\nScene 2: [Show the character goal.]\nScene 3: [Introduce a visual obstacle.]\nScene 4: [The character makes a choice.]\nScene 5: [Show the consequence.]\nScene 6: [Original ending and closing image.]\nVoiceover: [Write original lines after reviewing reference technique notes.]', jid)
    prompts = agent_call('Visual Director', 'Create a consistent character and location bible, then six numbered standalone AI video prompts. Each prompt states camera framing, one action, lighting, palette and approximately 8 seconds. All visual content must be original.', brief + '\nStory:\n' + story,
                         'Character bible: [Name, original appearance, clothes, recurring prop.]\nLocation bible: [Original setting, lighting and palette.]\nScene 1-6 prompts: For each scene, specify the same character bible, camera, action, lighting, palette and 9:16 composition. Replace placeholders after reviewing the story.', jid)
    edit = agent_call('Editor', 'Write a practical edit and sound plan for six approximately 8-second vertical clips. Include transitions, sound effects, licensed/original music, captions and continuity check. Do not pretend to have rendered clips.', brief + '\nStory:\n' + story + '\nPrompts:\n' + prompts,
                      'Assembly: generate or film six original scene clips, verify character continuity, assemble in story order, add licensed sound and captions, review timing, export 1080x1920 MP4. No scenes have been rendered yet.', jid)
    distribution = agent_call('Distributor', 'Write an honest original-film title, four platform captions (YouTube, Facebook, Instagram, TikTok), and an AI-generated-content disclosure where required. Do not claim the film exists until rendered.', brief,
                              f'Title: {topic} | Original AI Short Film by Clip4U\nYouTube: An original short film from Clip4U. #AIShortFilm\nFacebook: A new original story from Clip4U.\nInstagram: A cinematic original short from Clip4U.\nTikTok: Would you watch a longer version? Original AI short film.\nDisclosure: Created with AI-assisted production tools.', jid)
    log(jid, 'Reviewer', 'Movie package ready; review originality, scene clips, rights and final edit before export')
    return {'mode': 'ai' if os.environ.get('OPENAI_API_KEY') else 'starter_templates',
            'kind': 'movie', 'research': reference, 'script': story, 'scene_prompts': prompts,
            'edit_plan': edit, 'distribution': distribution, 'platforms': PLATFORMS,
            'review_checklist': ['Original researched story and characters', 'No reference footage in final film',
                                 'Generate and check each scene', 'Licensed sound and disclosure',
                                 'Approve final edit before publishing']}


def process_due():
    with connect() as c:
        row = c.execute("SELECT * FROM jobs WHERE status='queued' AND due_at<=? ORDER BY due_at LIMIT 1", (now(),)).fetchone()
        if not row:
            return
        changed = c.execute("UPDATE jobs SET status='working',updated_at=? WHERE id=? AND status='queued'", (now(), row['id']))
        if changed.rowcount != 1:
            return
    job = dict(row)
    try:
        if job['source'] == 'narrated':
            spec = narrated.plan(job['topic'], job['angle'])
            draft = narrated.render(spec, DATA / 'narrated' / job['id'], DATA / 'media' / (job['id']+'-movie.mp4'), lambda message: log(job['id'], 'Narrated Studio', message))
        else:
            draft = build_draft(job)
        with connect() as c:
            c.execute("UPDATE jobs SET draft=?,status=?,updated_at=? WHERE id=?", (json.dumps(draft), 'video_review' if job['source']=='narrated' else 'review', now(), job['id']))
    except Exception as exc:
        with connect() as c:
            c.execute("UPDATE jobs SET status='failed',error=?,updated_at=? WHERE id=?", (str(exc)[:500], now(), job['id']))
        log(job['id'], 'Coordinator', 'Job failed; inspect error before retry')


def maybe_schedule():
    config = settings()
    current = datetime.now(timezone.utc)
    day = current.date().isoformat()
    if config['autopilot'] != 'true' or current.hour < int(config['daily_hour_utc']) or config['last_day'] == day:
        return
    with connect() as c:
        total = c.execute("SELECT count(*) FROM jobs WHERE source='autopilot'").fetchone()[0]
    create_job(PILLARS[total % len(PILLARS)], 'Practical advice for Filipino creators and small businesses', source='autopilot', kind='creator')
    set_setting('last_day', day)


def process_generation():
    with connect() as c:
        row = c.execute("SELECT g.* FROM generation_scenes g JOIN jobs j ON j.id=g.job_id WHERE j.status='generating' AND g.status IN ('submitted','pending') ORDER BY j.created_at,g.number LIMIT 1").fetchone()
        if not row:
            return
        scene = dict(row)
        jid, n = scene['job_id'], scene['number']
        if scene['status'] == 'pending':
            # A crash after submission but before the request ID is saved must never charge twice.
            c.execute("UPDATE generation_scenes SET status='submitting' WHERE job_id=? AND number=? AND status='pending'", (jid, n))
    try:
        if scene['status'] == 'pending':
            result = video_provider.submit(scene)
            if not result.get('request_id') or not result.get('status_url') or not result.get('response_url'):
                raise ValueError('Provider did not return tracking URLs; do not resubmit automatically')
            with connect() as c:
                c.execute("UPDATE generation_scenes SET status='submitted',request_id=?,status_url=?,response_url=? WHERE job_id=? AND number=?",
                          (result['request_id'], result['status_url'], result['response_url'], jid, n))
            log(jid, 'Video Generator', f'Scene {n} submitted to paid video provider')
            return
        status = video_provider.queue_json(scene['status_url'])
        if status.get('status') != 'COMPLETED':
            return
        if status.get('error'):
            raise ValueError(str(status['error'])[:200])
        result = video_provider.queue_json(scene['response_url'])
        url = result['video']['url']
        path = DATA / 'media' / f'{jid}-scene-{n}.mp4'
        try:
            video_provider.save_video(url, path)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        with connect() as c:
            c.execute("UPDATE generation_scenes SET status='done' WHERE job_id=? AND number=?", (jid, n))
            remaining = c.execute("SELECT count(*) FROM generation_scenes WHERE job_id=? AND status!='done'", (jid,)).fetchone()[0]
        log(jid, 'Video Generator', f'Scene {n} generated and stored; {remaining} remaining')
        if remaining == 0:
            assemble(jid, generated=True)
            with connect() as c:
                c.execute("UPDATE jobs SET status='video_review',updated_at=? WHERE id=?", (now(), jid))
            log(jid, 'Editor', 'Generated review video ready for owner evaluation')
    except Exception as exc:
        with connect() as c:
            c.execute("UPDATE jobs SET status='generation_failed',error=?,updated_at=? WHERE id=?", (str(exc)[:500], now(), jid))
            c.execute("UPDATE generation_scenes SET status='failed',error=? WHERE job_id=? AND number=?", (str(exc)[:300], jid, n))
        log(jid, 'Video Generator', f'Scene {n} stopped; no automatic paid retry')


def process_production():
    with connect() as c:
        row=c.execute("SELECT id,reference_file FROM production_runs WHERE status='queued' ORDER BY created_at LIMIT 1").fetchone()
        if not row:return
        rid=row['id']
        changed=c.execute("UPDATE production_runs SET status='rendering',updated_at=? WHERE id=? AND status='queued'",(now(),rid))
        if changed.rowcount!=1:return
    try:
        reference=DATA/'media'/row['reference_file'] if row['reference_file'] else None
        if reference and not reference.is_file():raise FileNotFoundError('Uploaded reference was not available in this deployment')
        report=revise_pilot(DATA/'production'/rid,reference=reference,max_passes=3)
        status='creative_review' if report['mechanical_pass'] else 'needs_revision'
        with connect() as c:
            c.execute('UPDATE production_runs SET status=?,report=?,updated_at=? WHERE id=?',
                      (status,json.dumps(report),now(),rid))
        log(None,'Reviewer',f'Pilot {rid[:8]}: {status}; publishing blocked pending creative and account review')
    except Exception as exc:
        with connect() as c:
            c.execute("UPDATE production_runs SET status='failed',error=?,updated_at=? WHERE id=?",(str(exc)[:300],now(),rid))
        log(None,'Coordinator',f'Pilot {rid[:8]} failed during revision')


async def worker():
    while True:
        try:
            await asyncio.to_thread(maybe_schedule)
            await asyncio.to_thread(process_due)
            await asyncio.to_thread(process_generation)
            await asyncio.to_thread(process_production)
        except Exception as exc:
            log(None, 'Coordinator', 'Worker error: ' + str(exc)[:180])
        await asyncio.sleep(4)


@asynccontextmanager
async def lifespan(app):
    initialize()
    # One worker process only; compose starts a single uvicorn worker.
    with connect() as c:
        c.execute("UPDATE jobs SET status='queued' WHERE status='working'")
        c.execute("UPDATE jobs SET status='generation_failed',error='Submission was interrupted; inspect provider billing before retrying' WHERE status='generating' AND id IN (SELECT job_id FROM generation_scenes WHERE status='submitting')")
        c.execute("UPDATE production_runs SET status='queued' WHERE status='rendering'")
    task = asyncio.create_task(worker())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title='Clip4U Bot Team', lifespan=lifespan)
app.mount('/static', StaticFiles(directory=BASE / 'app' / 'static'), name='static')


@app.get('/health')
def health():
    with connect() as c:
        c.execute('SELECT 1').fetchone()
    return {'status': 'ok'}


@app.get('/')
def home():
    return FileResponse(BASE / 'app' / 'static' / 'index.html')


@app.get('/api/status', dependencies=[Depends(require_token)])
def status():
    with connect() as c:
        counts = {r['status']: r['n'] for r in c.execute('SELECT status,count(*) n FROM jobs GROUP BY status')}
    return {'counts': counts, 'autopilot': settings(), 'ai_connected': bool(os.environ.get('OPENAI_API_KEY')),
            'video_connected': bool(os.environ.get('FAL_KEY')),
            'publishing': 'blocked until creative review and platform connection', 'platforms': PLATFORMS}


@app.post('/api/production/revise', dependencies=[Depends(require_token)])
def start_revision():
    with connect() as c:
        active=c.execute("SELECT id,status FROM production_runs WHERE status IN ('queued','rendering') LIMIT 1").fetchone()
        if active:return dict(active)
        rid=uuid.uuid4().hex
        c.execute('INSERT INTO production_runs(id,status,created_at,updated_at) VALUES(?,?,?,?)',
                  (rid,'queued',now(),now()))
    return {'id':rid,'status':'queued'}


@app.post('/api/production/reference', dependencies=[Depends(require_token)])
async def revise_with_reference(file: UploadFile = File(...)):
    if (file.content_type or '').split(';')[0] not in ('video/mp4','video/quicktime','video/webm'):
        raise HTTPException(415,'Upload MP4, MOV or WebM')
    with connect() as c:
        active=c.execute("SELECT id,status FROM production_runs WHERE status IN ('queued','rendering') LIMIT 1").fetchone()
    if active:raise HTTPException(409,'Wait for the current revision to finish')
    rid=uuid.uuid4().hex
    name=f'{rid}-reference.mp4';path=DATA/'media'/name;size=0
    try:
        with path.open('wb') as output:
            while chunk:=await file.read(1024*1024):
                size+=len(chunk)
                if size>80*1024*1024:raise HTTPException(413,'Reference limit is 80 MB')
                output.write(chunk)
        with connect() as c:
            c.execute('INSERT INTO production_runs(id,status,created_at,updated_at,reference_file) VALUES(?,?,?,?,?)',
                      (rid,'queued',now(),now(),name))
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {'id':rid,'status':'queued','bytes':size,
            'note':'Measures visual profile and renders the existing pilot; new style direction still needs an artist or code changes'}


@app.get('/api/production/latest', dependencies=[Depends(require_token)])
def latest_revision():
    with connect() as c:
        row=c.execute('SELECT * FROM production_runs ORDER BY created_at DESC LIMIT 1').fetchone()
    if not row:return {'status':'not_started'}
    result=dict(row);result['report']=json.loads(result['report']) if result['report'] else None
    return result


@app.get('/api/production/{run_id}/video', dependencies=[Depends(require_token)])
def revision_video(run_id: str):
    with connect() as c:
        row=c.execute('SELECT report FROM production_runs WHERE id=?',(run_id,)).fetchone()
    if not row or not row['report']:raise HTTPException(404,'Review cut is not ready')
    report=json.loads(row['report']); path=Path(report['chosen']).resolve()
    if not path.is_relative_to((DATA/'production'/run_id).resolve()) or not path.is_file():
        raise HTTPException(404,'Review cut is unavailable')
    return FileResponse(path,media_type='video/mp4',filename='Clip4U-revision.mp4')


@app.get('/api/jobs', dependencies=[Depends(require_token)])
def jobs():
    with connect() as c:
        ids = [r['id'] for r in c.execute('SELECT id FROM jobs ORDER BY created_at DESC LIMIT 100')]
    return [one(jid) for jid in ids]


@app.post('/api/jobs', dependencies=[Depends(require_token)])
def add_job(payload: NewJob):
    return create_job(payload.topic.strip(), payload.angle.strip(), payload.due_at,
                      kind=payload.kind, reference_notes=payload.reference_notes.strip())


@app.get('/api/jobs/{job_id}', dependencies=[Depends(require_token)])
def get_job(job_id: str):
    return one(job_id)


@app.get('/api/jobs/{job_id}/events', dependencies=[Depends(require_token)])
def events(job_id: str):
    one(job_id)
    with connect() as c:
        return [dict(r) for r in c.execute('SELECT agent,message,created_at FROM events WHERE job_id=? ORDER BY id', (job_id,))]


@app.post('/api/jobs/{job_id}/approve', dependencies=[Depends(require_token)])
def approve(job_id: str):
    job = one(job_id)
    if job['status'] not in ('review', 'video_review'):
        raise HTTPException(409, 'Job must be in draft or video review')
    with connect() as c:
        c.execute("UPDATE jobs SET status='approved',approved_at=?,updated_at=? WHERE id=?", (now(), now(), job_id))
    log(job_id, 'Coordinator', 'Human approved export; no platform post was sent')
    return one(job_id)


@app.post('/api/jobs/{job_id}/generate', dependencies=[Depends(require_token)])
def generate(job_id: str):
    one(job_id)
    raise HTTPException(410, 'Paid scene generation is disabled. Use the local educational cartoon revision loop.')


@app.put('/api/jobs/{job_id}/draft', dependencies=[Depends(require_token)])
def edit_draft(job_id: str, payload: DraftEdit):
    job = one(job_id)
    if job['status'] != 'review':
        raise HTTPException(409, 'Only drafts in review can be edited')
    draft = job['draft']
    draft.update(payload.model_dump(exclude_none=True))
    draft['edited_by_owner'] = True
    with connect() as c:
        c.execute('UPDATE jobs SET draft=?,updated_at=? WHERE id=?', (json.dumps(draft), now(), job_id))
    log(job_id, 'Reviewer', 'Owner edited draft before approval')
    return one(job_id)


@app.post('/api/jobs/{job_id}/retry', dependencies=[Depends(require_token)])
def retry(job_id: str):
    job = one(job_id)
    if job['status'] != 'failed':
        raise HTTPException(409, 'Only failed jobs can be retried')
    with connect() as c:
        c.execute("UPDATE jobs SET status='queued',error=NULL,due_at=?,updated_at=? WHERE id=?", (now(), now(), job_id))
    log(job_id, 'Coordinator', 'Queued retry')
    return one(job_id)


@app.get('/api/jobs/{job_id}/bundle', dependencies=[Depends(require_token)])
def bundle(job_id: str):
    job = one(job_id)
    if job['status'] != 'approved':
        raise HTTPException(409, 'Approve before exporting')
    return {'brand': 'Clip4U', 'topic': job['topic'], 'approved_at': job['approved_at'],
            'draft': job['draft'], 'media': job['media'], 'note': 'Publish manually on each platform after final review.'}


@app.put('/api/autopilot', dependencies=[Depends(require_token)])
def autopilot(payload: Autopilot):
    set_setting('autopilot', str(payload.enabled).lower())
    set_setting('daily_hour_utc', str(payload.daily_hour_utc))
    return settings()


@app.post('/api/jobs/{job_id}/media', dependencies=[Depends(require_token)])
async def upload(job_id: str, file: UploadFile = File(...)):
    job = one(job_id)
    if job['status'] not in ('review', 'approved'):
        raise HTTPException(409, 'Wait for the draft')
    if (file.content_type or '').split(';')[0] not in ('video/mp4', 'video/quicktime', 'video/webm'):
        raise HTTPException(415, 'Use MP4, MOV, or WebM video')
    ext = {'video/mp4': '.mp4', 'video/quicktime': '.mov', 'video/webm': '.webm'}[file.content_type.split(';')[0]]
    path = DATA / 'media' / (job_id + ext)
    size = 0
    try:
        with path.open('wb') as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 250 * 1024 * 1024:
                    raise HTTPException(413, 'Video limit is 250 MB')
                out.write(chunk)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    with connect() as c:
        c.execute('UPDATE jobs SET media=?,updated_at=? WHERE id=?', (path.name, now(), job_id))
    log(job_id, 'Editor', 'Creator video uploaded; ready to cut a vertical clip')
    return {'media': path.name, 'bytes': size}


@app.post('/api/jobs/{job_id}/reference', dependencies=[Depends(require_token)])
async def upload_reference(job_id: str, file: UploadFile = File(...)):
    job = one(job_id)
    if job['kind'] != 'movie' or job['status'] != 'awaiting_reference':
        raise HTTPException(409, 'Reference upload is available only for a waiting movie brief')
    if (file.content_type or '').split(';')[0] not in ('video/mp4', 'video/quicktime', 'video/webm'):
        raise HTTPException(415, 'Use an MP4, MOV or WebM reference')
    path = DATA / 'media' / (job_id + '-reference.mp4')
    size = 0
    try:
        with path.open('wb') as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 80 * 1024 * 1024:
                    raise HTTPException(413, 'Reference limit is 80 MB')
                out.write(chunk)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    with connect() as c:
        c.execute("UPDATE jobs SET reference_file=?,status='queued',updated_at=? WHERE id=? AND status='awaiting_reference'",
                  (path.name, now(), job_id))
    log(job_id, 'Reference Analyst', 'Reference clip received; queued visual-technique analysis')
    return one(job_id)


@app.post('/api/jobs/{job_id}/scene/{scene_number}', dependencies=[Depends(require_token)])
async def upload_scene(job_id: str, scene_number: int, file: UploadFile = File(...)):
    job = one(job_id)
    if job['kind'] != 'movie' or job['status'] not in ('review', 'approved') or not 1 <= scene_number <= 12:
        raise HTTPException(409, 'Upload scenes 1 to 12 after the movie package is drafted')
    if (file.content_type or '').split(';')[0] not in ('video/mp4', 'video/quicktime', 'video/webm'):
        raise HTTPException(415, 'Use an MP4, MOV or WebM scene')
    path = DATA / 'media' / f'{job_id}-scene-{scene_number}.mp4'
    size = 0
    try:
        with path.open('wb') as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 40 * 1024 * 1024:
                    raise HTTPException(413, 'Scene limit is 40 MB')
                out.write(chunk)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    log(job_id, 'Editor', f'Scene {scene_number} uploaded for assembly')
    return {'scene_number': scene_number, 'bytes': size}


@app.post('/api/jobs/{job_id}/assemble', dependencies=[Depends(require_token)])
def assemble(job_id: str, generated: bool = False):
    job = one(job_id)
    if job['kind'] != 'movie' or job['status'] != ('generating' if generated else 'approved'):
        raise HTTPException(409, 'Approve the movie package before assembly')
    sources = [DATA / 'media' / f'{job_id}-scene-{i}.mp4' for i in range(1, 13)]
    count = sum(p.is_file() for p in sources)
    if count < 2 or not all(p.is_file() for p in sources[:count]):
        raise HTTPException(409, 'Upload at least two consecutively numbered scenes')
    normalized = []
    for i, source in enumerate(sources[:count], 1):
        output = DATA / 'media' / f'{job_id}-normalized-{i}.mp4'
        command = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(source),
                   '-t', '20', '-vf', 'scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p',
                   '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24']
        if generated:
            command += ['-map', '0:v:0', '-map', '0:a:0', '-c:a', 'aac', '-ar', '48000', '-ac', '2']
        else:
            command += ['-an']
        command.append(str(output))
        try:
            run = subprocess.run(command, capture_output=True, text=True, timeout=180)
        except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
            raise HTTPException(500, 'Scene processing failed: ' + str(exc)) from exc
        if run.returncode or not output.is_file() or output.stat().st_size == 0:
            raise HTTPException(422, f'Scene {i} could not be processed: ' + run.stderr[:200])
        normalized.append(output)
    playlist = DATA / 'media' / f'{job_id}-playlist.txt'
    playlist.write_text(''.join(f"file '{p.name}'\n" for p in normalized))
    final = DATA / 'media' / f'{job_id}-movie.mp4'
    try:
        run = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
                              '-f', 'concat', '-safe', '0', '-i', str(playlist), '-c', 'copy', '-movflags', '+faststart', str(final)],
                             capture_output=True, text=True, timeout=180)
    finally:
        playlist.unlink(missing_ok=True)
        for p in normalized:
            p.unlink(missing_ok=True)
    if run.returncode or not final.is_file() or final.stat().st_size == 0:
        raise HTTPException(422, 'Movie assembly failed: ' + run.stderr[:200])
    log(job_id, 'Editor', f'Assembled {count} original scenes into a 9:16 review cut')
    return {'scenes': count, 'download': f'/api/jobs/{job_id}/movie',
            'audio': 'provider-generated audio; owner must review voices, sound and rights' if generated else 'silent review cut; add licensed sound before publishing'}


@app.get('/api/jobs/{job_id}/movie', dependencies=[Depends(require_token)])
def movie(job_id: str):
    one(job_id)
    path = DATA / 'media' / f'{job_id}-movie.mp4'
    if not path.is_file():
        raise HTTPException(404, 'Assemble a movie first')
    return FileResponse(path, media_type='video/mp4', filename='Clip4U-original-movie.mp4')


@app.post('/api/jobs/{job_id}/cards/render', dependencies=[Depends(require_token)])
def render_content_cards(job_id: str):
    job = one(job_id)
    if job['kind'] != 'creator' or job['status'] not in ('review', 'approved') or not job['draft'] or not job['draft'].get('cards'):
        raise HTTPException(409, 'A prepared creator post is required')
    target = DATA / 'media' / f'{job_id}-cards.mp4'
    try:
        community_content.render_cards(job['draft']['cards'], target)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(500, str(exc)) from exc
    log(job_id, 'Editor', 'Rendered a silent 25-second vertical card preview without a video API')
    return {'download': f'/api/jobs/{job_id}/cards/video', 'audio': 'silent preview; add original voice or licensed music before publishing'}


@app.get('/api/jobs/{job_id}/cards/video', dependencies=[Depends(require_token)])
def content_cards_video(job_id: str):
    one(job_id)
    path = DATA / 'media' / f'{job_id}-cards.mp4'
    if not path.is_file():
        raise HTTPException(404, 'Render the cards first')
    return FileResponse(path, media_type='video/mp4', filename='Clip4U-community-preview.mp4')


@app.post('/api/jobs/{job_id}/clip', dependencies=[Depends(require_token)])
def clip(job_id: str, spec: ClipSpec):
    job = one(job_id)
    if not job['media']:
        raise HTTPException(409, 'Upload your original video first')
    source = DATA / 'media' / job['media']
    target = DATA / 'media' / (job_id + '-vertical.mp4')
    command = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(spec.start_seconds),
               '-i', str(source), '-t', str(spec.duration_seconds), '-vf',
               'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2',
               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-c:a', 'aac', '-movflags', '+faststart', str(target)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=240)
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        raise HTTPException(500, 'FFmpeg failed: ' + str(exc)) from exc
    if result.returncode or not target.is_file() or target.stat().st_size == 0:
        raise HTTPException(422, 'Unable to render video: ' + result.stderr[:250])
    log(job_id, 'Editor', 'Rendered vertical video from creator footage')
    return {'filename': target.name, 'download': f'/api/jobs/{job_id}/video'}


@app.get('/api/jobs/{job_id}/video', dependencies=[Depends(require_token)])
def video(job_id: str):
    one(job_id)
    path = DATA / 'media' / (job_id + '-vertical.mp4')
    if not path.is_file():
        raise HTTPException(404, 'Render a clip first')
    return FileResponse(path, media_type='video/mp4', filename='Clip4U-' + job_id[:8] + '.mp4')


class NarratedRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=240)
    script: str = Field(default='', max_length=2604)

@app.get('/api/narrated/topics')
def narrated_topics():
    return [{'topic':v['aliases'][0], 'title':v['title']} for v in narrated.TOPICS.values()]

@app.post('/api/narrated', dependencies=[Depends(require_token)])
def create_narrated(payload: NarratedRequest):
    try:
        narrated.plan(payload.topic, payload.script)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    with connect() as c:
        active=c.execute("SELECT id FROM jobs WHERE source='narrated' AND status IN ('queued','working') LIMIT 1").fetchone()
    if active:
        raise HTTPException(409, 'A narrated video is already queued or rendering. Check the queue first.')
    return create_job(payload.topic, angle=payload.script, source='narrated', kind='movie', reference_notes='Narrated storyboard; no reference upload required')
