"""Bounded CPU revision loop for the educational Clip4U pilot.

Mechanical checks only. A motion score cannot judge story clarity, aesthetics,
rights, or whether a video is ready to publish. No platform API is called here.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

from app.educational_pilot import pilot_package
from app.production.idea_sound import make as make_soundbed

VOICE_IDS={'n1','n2','n3','n4','n5','h1','n6','n7'}
PACES=('measured','fast','rapid')
PROFILE_PATH=Path(__file__).resolve().parent/'reference_profile.json'


def run(*cmd,env=None):
    return subprocess.run(cmd,check=True,capture_output=True,text=True,env=env).stdout


def probe(path):
    data=json.loads(run('ffprobe','-v','error','-show_entries','format=duration','-show_entries',
                        'stream=codec_name,width,height,r_frame_rate','-of','json',str(path)))
    streams=data['streams']; video=next((s for s in streams if s['codec_name']=='h264'),{})
    audio=next((s for s in streams if s['codec_name']=='aac'),{})
    return {'duration':float(data['format']['duration']),'width':video.get('width'),
            'height':video.get('height'),'fps':video.get('r_frame_rate'),'audio':bool(audio)}


def cadence(path):
    """Adjacent-frame movement, not a claim that the character acting is good."""
    p=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-t','30','-vf',
                      'fps=30,scale=72:128,format=gray','-f','rawvideo','pipe:1'],
                     capture_output=True,check=True)
    f=np.frombuffer(p.stdout,np.uint8).reshape(-1,128,72).astype(np.float32)
    delta=np.abs(f[1:]-f[:-1]).mean((1,2))
    return {'mean_frame_change':round(float(delta.mean()),2),
            'near_static_fraction':round(float(np.mean(delta<.5)),3),
            'hard_cut_fraction':round(float(np.mean(delta>18)),3)}


def motion_rate(path):
    p=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-vf','fps=1,scale=90:160,format=gray',
                      '-f','rawvideo','pipe:1'],capture_output=True,check=True)
    frames=np.frombuffer(p.stdout,np.uint8).reshape(-1,160,90).astype(np.float32)
    if len(frames)<2:return 0.0
    changes=np.abs(frames[1:]-frames[:-1]).mean((1,2))
    return round(float(np.mean(changes>10)),3)


def visual_profile(path):
    p=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-vf',
                      'fps=2,scale=90:160,format=rgb24','-f','rawvideo','pipe:1'],
                     capture_output=True,check=True)
    frames=np.frombuffer(p.stdout,np.uint8).reshape(-1,160,90,3).astype(np.float32)
    return {'mean_rgb':[round(float(x),1) for x in frames.mean((0,1,2))],
            'mean_temporal_difference':round(float(np.abs(frames[1:]-frames[:-1]).mean()),1),
            'dark_fraction':round(float(np.mean(frames.mean(3)<55)),2),
            'motion_rate':motion_rate(path)}


def continuity():
    story=pilot_package()['script']
    count=sum(f'\n{i} ·' in story for i in range(1,9))
    root=Path(__file__).resolve().parent/'idea_voices'
    voice={p.stem for p in (root/'voice').glob('*.wav')}
    cues={json.loads(p.read_text())['id'] for p in (root/'generated/cache').glob('*.json')}
    return {'planned_scenes':count,'voices_complete':VOICE_IDS<=voice,
            'mouth_cues_complete':VOICE_IDS<=cues}


def render(root,pace,output):
    root.mkdir(parents=True,exist_ok=True)
    raw=root/(pace+'-raw.mp4'); pcm=root/'original-idea-sound.pcm'
    if not pcm.exists():make_soundbed(pcm)
    env=os.environ.copy();env['CLIP4U_PACE']=pace
    subprocess.run([sys.executable,'-m','app.production.idea_episode',
                    str(Path(__file__).resolve().parent/'idea_voices'),str(raw)],
                   check=True,env=env,stdout=subprocess.DEVNULL)
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',str(raw),
                    '-f','s16le','-ar','22050','-ac','1','-i',str(pcm),
                    '-filter_complex','[0:a]volume=1[voice];[1:a]volume=.65[bed];'
                    '[voice][bed]amix=inputs=2:duration=first:normalize=0[a]',
                    '-map','0:v','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','30',
                    '-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(output)],check=True)
    raw.unlink(missing_ok=True)


def revise(output_dir, reference=None, max_passes=3):
    root=Path(output_dir);root.mkdir(parents=True,exist_ok=True)
    reference_visual=visual_profile(reference) if reference else json.loads(PROFILE_PATH.read_text())['measured']
    reference_rate=reference_visual['motion_rate']
    target=max(.4,min(.8,reference_rate*.7))
    stable=continuity();attempts=[];chosen=None
    for pace in PACES[:max(1,min(max_passes,3))]:
        candidate=root/(f'pilot-{pace}.mp4')
        render(root,pace,candidate)
        metadata=probe(candidate);motion=motion_rate(candidate);flow=cadence(candidate)
        mechanical=(abs(metadata['duration']-40)<1 and metadata['width']==720 and
                    metadata['height']==1280 and metadata['fps']=='30/1' and metadata['audio'] and
                    motion>=target and flow['mean_frame_change']>=2.5 and
                    flow['near_static_fraction']<=.1 and
                    flow['hard_cut_fraction']<=.05 and
                    stable['planned_scenes']==8 and stable['voices_complete'] and stable['mouth_cues_complete'])
        attempt_visual=visual_profile(candidate)
        attempts.append({'pace':pace,'file':str(candidate),'motion_rate':motion,
                         'motion_target':round(target,3),'media':metadata,'cadence':flow,
                         'mechanical_pass':mechanical,
                         'visual_profile':attempt_visual,
                         'revision_note':'Increase continuous character, prop and camera movement' if (motion<target or flow['mean_frame_change']<2.5 or flow['near_static_fraction']>.1) else 'Check story clarity, visual quality and rights'})
        if chosen and chosen!=candidate:chosen.unlink(missing_ok=True)
        chosen=candidate
        if mechanical:break
    report={'story':stable,'reference_motion_rate':reference_rate,
            'reference_profile':reference_visual,
            'reference_cadence_examples':json.loads(PROFILE_PATH.read_text()).get('motion_baseline_30fps'),
            'attempts':attempts,
            'chosen':str(chosen),'mechanical_pass':attempts[-1]['mechanical_pass'],
            'creative_review':'required: the reference has dimensional artwork and nuanced character acting that this 2D renderer cannot match automatically',
            'publish_ready':False,
            'publish_block':'Creative quality cannot be certified by motion/format checks; publishing credentials are not configured.'}
    (root/'review.json').write_text(json.dumps(report,indent=2))
    return report


if __name__=='__main__':
    print(json.dumps(revise(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None),indent=2))
