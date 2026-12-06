"""fal queue adapter for original scene generation. No request is sent without FAL_KEY."""
import json
import os
import re
from urllib.parse import urlparse
from urllib.request import Request, urlopen

MODEL = 'fal-ai/kling-video/v3/standard/text-to-video'
PRICE_PER_SECOND_USD = 0.126  # Audio on, published model rate; verify before spending.


def scenes(draft):
    prompts = draft['scene_prompts']
    bible = prompts.split('\n\n1 ·', 1)[0]
    script = draft['script']
    result = []
    for match in re.finditer(r'(?m)^(\d{1,2}) · (\d+)s · (.+)$', prompts):
        number, duration, description = int(match[1]), int(match[2]), match[3]
        dialogue = re.search(rf'(?m)^{number} · [^\n]+', script)
        if not 3 <= duration <= 15 or number != len(result) + 1:
            raise ValueError('Scene numbers must be sequential, with 3–15 seconds per scene')
        text = f'{bible}\nScene {number}: {description}\nStory and dialogue: {dialogue[0] if dialogue else ""}\nOriginal actors and voices; no text or logos in footage.'
        result.append({'number': number, 'duration': duration, 'prompt': text[:6500]})
    if not result or len(result) > 12:
        raise ValueError('This generator requires 1–12 numbered scenes')
    return result


def queue_json(url, payload=None):
    if urlparse(url).scheme != 'https' or urlparse(url).hostname != 'queue.fal.run':
        raise ValueError('Unexpected provider queue URL')
    key = os.environ.get('FAL_KEY')
    if not key:
        raise RuntimeError('FAL_KEY is not configured')
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(url, data=data, headers={'Authorization': 'Key ' + key,
                                           'Content-Type': 'application/json'})
    with urlopen(req, timeout=45) as response:
        return json.load(response)


def submit(scene):
    return queue_json('https://queue.fal.run/' + MODEL, {
        'prompt': scene['prompt'], 'duration': str(scene['duration']),
        'aspect_ratio': '9:16', 'generate_audio': True,
        'negative_prompt': 'blur, distorted anatomy, flickering faces, captions, logos, watermark',
    })


def provider_url(url):
    parsed = urlparse(url)
    host = parsed.hostname or ''
    return parsed.scheme == 'https' and (host == 'storage.googleapis.com' or
                                         host == 'fal.media' or host.endswith('.fal.media'))


def save_video(url, target, limit=80 * 1024 * 1024):
    if not provider_url(url):
        raise ValueError('Unexpected provider media URL')
    req = Request(url, headers={'User-Agent': 'Clip4U/1.0'})
    with urlopen(req, timeout=120) as response, target.open('wb') as out:
        if not provider_url(response.url):
            raise ValueError('Provider download redirected unexpectedly')
        size = 0
        while chunk := response.read(1024 * 1024):
            size += len(chunk)
            if size > limit:
                raise ValueError('Generated scene exceeds 80 MB')
            out.write(chunk)
    return size
