"""Original, self-contained creator posts and a no-API vertical card renderer."""

import subprocess
from pathlib import Path


TOPICS = [
    'Why people skip your first three seconds',
    'Make one idea into four useful posts',
    'A phone-only video workflow for small businesses',
    'Turn audience questions into your next post',
]

POSTS = {
    TOPICS[0]: {
        'hook': 'People scroll past your video? Try this first.',
        'steps': [
            'Start with the exact problem your viewer has.',
            'Show the outcome before explaining the process.',
            'Cut the intro and get to the example.',
        ],
        'example': 'Instead of “Hi, welcome to my page,” try “Your product video looks dark? Face a window and watch this.”',
        'question': 'What makes you stop scrolling: a result, a question, or a surprising example?',
    },
    TOPICS[1]: {
        'hook': 'One useful tip can become four different posts.',
        'steps': [
            'Show the tip in a short video.',
            'Turn the steps into a swipeable checklist.',
            'Answer one common objection in a follow-up.',
        ],
        'example': 'For a lighting tip: show the window setup, post a three-step checklist, answer “What if I film at night?”, then share a before-and-after you made yourself.',
        'question': 'Which of your tips deserves a follow-up?',
    },
    TOPICS[2]: {
        'hook': 'You can make a useful product post with just your phone.',
        'steps': [
            'Film next to a window with a clean background.',
            'Record the product solving one specific problem.',
            'Add short captions and a clear next step.',
        ],
        'example': 'Selling a reusable bottle? Show the cap closing, the bottle fitting in a bag, and the size in your hand. Use your own footage and honest claims.',
        'question': 'What product would you like us to turn into a phone-only shot list?',
    },
    TOPICS[3]: {
        'hook': 'Your comments can give you your next content idea.',
        'steps': [
            'Find a real question people keep asking.',
            'Answer it with one visible example.',
            'Invite a specific follow-up question.',
        ],
        'example': 'If viewers ask how you add captions, show your own screen and the finished clip. Ask which step needs a slower tutorial.',
        'question': 'What creator question should Clip4U answer next?',
    },
}


def package(topic):
    post = POSTS[topic]
    steps = post['steps']
    script = ('HOOK: ' + post['hook'] + '\n\n' +
              '\n'.join(f'{i}. {step}' for i, step in enumerate(steps, 1)) +
              '\n\nEXAMPLE: ' + post['example'] + '\n\nASK: ' + post['question'])
    cards = [post['hook'], *steps, post['question']]
    return {
        'mode': 'original_ready_post', 'kind': 'creator',
        'research': 'Original practical advice. No product test, performance result, statistic, or platform algorithm claim is implied. Review the example against your own experience before publishing.',
        'script': script,
        'edit_plan': 'Use the included 25-second silent text-card cut as a starting asset. For a stronger post, replace the example card with your own phone recording or a real demonstration. Add your own voice or licensed audio, check mobile-safe captions, and review the export.',
        'distribution': (
            'Title: ' + topic + ' | Clip4U\n' +
            'YouTube: ' + post['hook'] + ' Three simple actions in this Short. ' + post['question'] + ' #Clip4U #CreatorTips\n' +
            'Facebook: ' + post['hook'] + ' ' + post['question'] + '\n' +
            'Instagram: Save this for your next post. ' + post['question'] + ' #Clip4U #ContentTips\n' +
            'TikTok: Try this in your next video. ' + post['question'] + ' #Clip4U #CreatorTips'),
        'cards': cards, 'platforms': ['youtube', 'facebook', 'instagram', 'tiktok'],
        'review_checklist': ['Confirm this advice fits your audience', 'Check caption readability and your own example', 'Add original voice or licensed audio if needed', 'Approve before publishing'],
    }


def render_cards(cards, target):
    """Generate a silent 720x1280 MP4 on CPU. Input is app-curated text only."""
    if len(cards) != 5 or any(len(card) > 130 for card in cards):
        raise ValueError('Expected five concise cards')
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    parts = []
    for i, card in enumerate(cards):
        # Text is passed through a text file so punctuation cannot become filter syntax.
        textfile = target.with_name(f'{target.stem}-card-{i}.txt')
        import textwrap
        textfile.write_text('\n'.join(textwrap.wrap(card, width=25)), encoding='utf-8')
        color = '0x071936' if i % 2 == 0 else '0x083657'
        part = target.with_name(f'{target.stem}-part-{i}.mp4')
        vf = (f'drawtext=textfile={textfile}:fontcolor=white:fontsize=54:'
              'line_spacing=20:x=(w-text_w)/2:y=(h-text_h)/2,'
              'drawtext=text=Clip4U:fontcolor=0x18c6ad:fontsize=42:x=60:y=70')
        cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
               '-f', 'lavfi', '-i', f'color=c={color}:s=720x1280:r=24:d=5',
               '-vf', vf, '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
               '-pix_fmt', 'yuv420p', '-t', '5', str(part)]
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=90)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f'Card {i + 1} could not be rendered') from exc
        parts.append((part, textfile))
    playlist = target.with_name(f'{target.stem}-playlist.txt')
    playlist.write_text(''.join(f"file '{part.name}'\n" for part, _ in parts))
    try:
        subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
                        '-f', 'concat', '-safe', '0', '-i', str(playlist), '-c', 'copy',
                        '-movflags', '+faststart', str(target)],
                       check=True, capture_output=True, timeout=60)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        target.unlink(missing_ok=True)
        raise RuntimeError('Card video could not be assembled') from exc
    finally:
        playlist.unlink(missing_ok=True)
        for part, textfile in parts:
            part.unlink(missing_ok=True)
            textfile.unlink(missing_ok=True)
    return target
