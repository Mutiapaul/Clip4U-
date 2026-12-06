import asyncio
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

BASE = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get('CLIP4U_DATA_DIR', str(BASE / 'data')))
DATA.mkdir(parents=True, exist_ok=True)
(DATA / 'media').mkdir(exist_ok=True)
DB = DATA / 'clip4u.sqlite3'
TOKEN = os.environ.get('CLIP4U_ADMIN_TOKEN', '')
if len(TOKEN) < 24:
    raise RuntimeError('Set CLIP4U_ADMIN_TOKEN to a random string of at least 24 characters')
PILLARS = ['AI video tool test', 'creator workflow experiment', 'before and after editing demonstration', 'practical creator tip']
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
        ''')
        c.execute("INSERT OR IGNORE INTO settings VALUES ('autopilot', 'false')")
        c.execute("INSERT OR IGNORE INTO settings VALUES ('daily_hour_utc', '2')")
        c.execute("INSERT OR IGNORE INTO settings VALUES ('last_day', '')")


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


def create_job(topic, angle='', due_at=None, source='manual'):
    job_id = uuid.uuid4().hex
    at = (due_at or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
    with connect() as c:
        c.execute('INSERT INTO jobs(id,topic,angle,status,created_at,due_at,updated_at,source) VALUES(?,?,?,?,?,?,?,?)',
                  (job_id, topic, angle, 'queued', now(), at, now(), source))
    log(job_id, 'Coordinator', 'Queued content brief')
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
    topic, angle, jid = job['topic'], job['angle'], job['id']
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
        draft = build_draft(job)
        with connect() as c:
            c.execute("UPDATE jobs SET draft=?,status='review',updated_at=? WHERE id=?", (json.dumps(draft), now(), job['id']))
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
    create_job(PILLARS[total % len(PILLARS)], 'Demonstrate with an original test and specific takeaway', source='autopilot')
    set_setting('last_day', day)


async def worker():
    while True:
        try:
            await asyncio.to_thread(maybe_schedule)
            await asyncio.to_thread(process_due)
        except Exception as exc:
            log(None, 'Coordinator', 'Worker error: ' + str(exc)[:180])
        await asyncio.sleep(4)


@asynccontextmanager
async def lifespan(app):
    initialize()
    # One worker process only; compose starts a single uvicorn worker.
    with connect() as c:
        c.execute("UPDATE jobs SET status='queued' WHERE status='working'")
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
            'publishing': 'manual export after approval', 'platforms': PLATFORMS}


@app.get('/api/jobs', dependencies=[Depends(require_token)])
def jobs():
    with connect() as c:
        ids = [r['id'] for r in c.execute('SELECT id FROM jobs ORDER BY created_at DESC LIMIT 100')]
    return [one(jid) for jid in ids]


@app.post('/api/jobs', dependencies=[Depends(require_token)])
def add_job(payload: NewJob):
    return create_job(payload.topic.strip(), payload.angle.strip(), payload.due_at)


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
    if job['status'] != 'review':
        raise HTTPException(409, 'Job must be in review')
    with connect() as c:
        c.execute("UPDATE jobs SET status='approved',approved_at=?,updated_at=? WHERE id=?", (now(), now(), job_id))
    log(job_id, 'Coordinator', 'Human approved export; no platform post was sent')
    return one(job_id)


@app.put('/api/jobs/{job_id}/draft', dependencies=[Depends(require_token)])
def edit_draft(job_id: str, payload: DraftEdit):
    job = one(job_id)
    if job['status'] != 'review':
        raise HTTPException(409, 'Only drafts in review can be edited')
    draft = job['draft']
    draft.update(payload.model_dump())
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
