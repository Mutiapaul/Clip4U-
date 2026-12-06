"""A CPU-rendered 2D proof scene for Clip4U's original storm pilot."""

import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DURATION = 540, 960, 24, 5.3
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
COLORS = {
    'ilya': {'skin': '#ad7458', 'shade': '#81513e', 'hair': '#211d30', 'coat': '#272a46', 'trim': '#d3aa55'},
    'oris': {'skin': '#ba9784', 'shade': '#8e6f64', 'hair': '#adb0bc', 'coat': '#33364d', 'trim': '#a28454'},
    'ren': {'skin': '#b87d5d', 'shade': '#865438', 'hair': '#271d2b', 'coat': '#9b682d', 'trim': '#e4b15c'},
}


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def cue_shape(cues, elapsed):
    ms = int(elapsed * 1000)
    return next((x['shape'] for x in cues if x['startMs'] <= ms < x['endMs']), 'X')


def center_text(draw, xy, value, size, fill, bold=False, stroke=0):
    draw.text(xy, value, font=font(size, bold), fill=fill, anchor='mm',
              stroke_width=stroke, stroke_fill='#07111f')


def palace(t):
    im = Image.new('RGB', (W, H), '#121c31')
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        d.line((0, y, W, y), fill=(int(17 + 17*k), int(27 + 14*k), int(47 + 19*k)))
    # Moonlit arch and stained-blue panes behind the court.
    d.ellipse((112, 70, 430, 540), fill='#182c49', outline='#87663e', width=12)
    d.rectangle((113, 225, 430, 590), fill='#182c49')
    d.ellipse((134, 95, 406, 515), fill='#284a6a')
    d.rectangle((135, 235, 406, 565), fill='#284a6a')
    d.line((270, 128, 270, 565), fill='#132943', width=14)
    d.line((140, 345, 400, 345), fill='#132943', width=13)
    for x in (20, 478):
        d.rectangle((x, 70, x+42, 704), fill='#756d6c', outline='#b4a081', width=5)
        d.rectangle((x-8, 65, x+50, 96), fill='#aa906b')
        d.rectangle((x-7, 670, x+49, 704), fill='#95846d')
    # The black bell and its pale, silent vibration.
    d.line((270, 44, 270, 120), fill='#ad8c5d', width=7)
    d.polygon([(207, 132), (335, 132), (350, 270), (190, 270)], fill='#101521', outline='#b38a4d', width=5)
    d.ellipse((193, 255, 347, 277), fill='#131722', outline='#bc955e', width=5)
    for n in range(3):
        a = 0.4 + 0.17*n + 0.04*math.sin(t*3)
        d.arc((270-90*a, 180-90*a, 270+90*a, 180+90*a), 200, 340, fill='#7e9fba', width=2)
    d.polygon([(0, 720), (540, 720), (540, 960), (0, 960)], fill='#38313c')
    for y in (746, 812, 890):
        d.line((0,y,540,y), fill='#5e4d48', width=3)
    d.line((270,720,130,960), fill='#715b4c', width=3)
    d.line((270,720,410,960), fill='#715b4c', width=3)
    for x in (84, 454):
        d.ellipse((x-16, 616, x+16, 644), fill='#efc973')
        d.polygon([(x-5,616),(x,595+int(3*math.sin(t*7+x))), (x+5,616)], fill='#ffdf91')
    return im


def actor(im, who, cx, base_y, scale, t, mouth='X', look='neutral'):
    c = COLORS[who]
    d = ImageDraw.Draw(im)
    s = scale
    def q(x): return int(x*s)
    bob = int(math.sin(4*t + (1 if who == 'oris' else 0))*2*s)
    y = base_y+bob
    # Shadow, cloak and torso; all figures are original simple cel designs.
    d.ellipse((cx-q(95), y-q(10), cx+q(95), y+q(12)), fill='#151526')
    d.polygon([(cx-q(87),y-q(30)),(cx-q(66),y-q(201)),(cx-q(31),y-q(219)),
               (cx+q(40),y-q(218)),(cx+q(72),y-q(194)),(cx+q(92),y-q(30))],
              fill=c['coat'], outline='#0a1426', width=max(2,q(4)))
    d.polygon([(cx-q(71),y-q(191)),(cx-q(21),y-q(205)),(cx-q(18),y-q(32)),(cx-q(74),y-q(35))],fill='#1b2038')
    d.polygon([(cx+q(26),y-q(212)),(cx+q(61),y-q(194)),(cx+q(75),y-q(46)),(cx+q(38),y-q(42))],fill='#1b2038')
    d.line((cx-q(19),y-q(185),cx+q(16),y-q(102)),fill=c['trim'],width=max(2,q(4)))
    if who == 'ren':
        d.polygon([(cx-q(35),y-q(203)),(cx+q(30),y-q(204)),(cx+q(20),y-q(171)),(cx-q(26),y-q(173))],fill='#dcaa62')
    if who == 'oris':
        d.arc((cx-q(47),y-q(229),cx+q(48),y-q(159)),2,178,fill='#c7a76c',width=max(3,q(8)))
    # Neck and face with one cel-shade edge.
    fy=y-q(280)
    d.rectangle((cx-q(20),fy+q(60),cx+q(20),fy+q(100)),fill=c['shade'])
    d.ellipse((cx-q(57),fy-q(80),cx+q(57),fy+q(80)), fill=c['skin'],outline='#1b1b2c',width=max(2,q(3)))
    d.pieslice((cx-q(57),fy-q(80),cx+q(57),fy+q(80)),65,115,fill=c['shade'])
    # Hairstyle: Ilya's short curls, Ren's tight curls, Oris's silver sweep.
    hair_y=fy-q(69)
    d.pieslice((cx-q(61),fy-q(93),cx+q(61),fy+q(33)),174,356,fill=c['hair'])
    for j in range(7 if who != 'oris' else 4):
        hx=cx+q((-47+j*16) if who != 'oris' else (-42+j*27))
        d.ellipse((hx-q(15),hair_y-q(22),hx+q(15),hair_y+q(9)),fill=c['hair'])
    eye_y=fy-q(5)
    for dx in (-24,24):
        d.ellipse((cx+q(dx-11),eye_y-q(7),cx+q(dx+10),eye_y+q(7)),fill='#fff2dc')
        d.ellipse((cx+q(dx-3),eye_y-q(5),cx+q(dx+5),eye_y+q(5)),fill='#272337')
        d.line((cx+q(dx-12),eye_y-q(17),cx+q(dx+10),eye_y-q(18 if look == 'angry' else 14)),fill=c['hair'],width=max(2,q(3)))
    my=fy+q(38)
    if mouth in ('X','A'):
        d.arc((cx-q(15),my-q(4),cx+q(15),my+q(7)),5,175,fill='#522737',width=max(2,q(3)))
    else:
        wide = 10 if mouth in ('D','E','F') else 16
        high = 16 if mouth in ('C','D','E') else 8
        d.ellipse((cx-q(wide),my-q(3),cx+q(wide),my+q(high)),fill='#53293b',outline='#291827',width=max(1,q(2)))
        if high>10: d.arc((cx-q(wide-3),my+q(2),cx+q(wide-3),my+q(high)),0,180,fill='#d88783',width=max(1,q(2)))


def render(scene_dir, destination):
    scene_dir, destination = Path(scene_dir), Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    cache = [json.loads(p.read_text()) for p in (scene_dir/'generated/cache').glob('*.json')]
    cues = {v['id']: v['mouthCues'] for v in cache}
    captions = [('s2a',.30,1.40,'Give him his voice back.'),
                ('s2b',1.67,3.67,'The bell takes what the crown commands.')]
    cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0',
         '-i',str(scene_dir/'voice/s2a.wav'),'-i',str(scene_dir/'voice/s2b.wav'),
         '-filter_complex','[1:a]adelay=300|300[a];[2:a]adelay=1670|1670[b];[a][b]amix=inputs=2:duration=longest:normalize=0,apad=whole_dur=5.3[aout]',
         '-map','0:v','-map','[aout]','-t',str(DURATION),'-vf','scale=720:1280',
         '-c:v','libx264','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-c:a','aac',
         '-movflags','+faststart',str(destination)]
    process=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for frame in range(round(DURATION*FPS)):
            t=frame/FPS
            im=palace(t)
            d=ImageDraw.Draw(im)
            focus='wide' if t<.65 else 'ilya' if t<1.65 else 'oris' if t<3.8 else 'ren'
            if focus=='wide':
                actor(im,'ilya',112,745,.72,t,cue_shape(cues['s2a'],t-.3),'angry')
                actor(im,'ren',270,770,.54,t,look='sad')
                actor(im,'oris',432,745,.77,t,cue_shape(cues['s2b'],t-1.67))
            else:
                # A close shot with a soft contrasting side panel and rim light.
                d.rectangle((0,300,W,770),fill='#111d31')
                d.arc((-200,250,730,980),225,320,fill='#d49b51',width=8)
                actor(im,focus,270,900,1.65,t,
                      cue_shape(cues['s2a'],t-.3) if focus=='ilya' else cue_shape(cues['s2b'],t-1.67) if focus=='oris' else 'X',
                      'angry' if focus=='ilya' else 'sad' if focus=='ren' else 'neutral')
            d=ImageDraw.Draw(im)
            d.rounded_rectangle((20,24,120,61),radius=12,fill='#0b1b2e',outline='#26cbb8',width=2)
            center_text(d,(70,43),'Clip4U',17,'#21d5bc',True)
            d.text((W//2,102),'THE GIRL WHO STOLE THE STORM',font=font(15,True),fill='#f4dfb9',anchor='mm')
            for _,start,end,line in captions:
                if start<=t<end:
                    d.rounded_rectangle((26,800,W-26,898),radius=16,fill='#0b1529',outline='#987c55',width=2)
                    if len(line)>32:
                        first,second='The bell takes what','the crown commands.'
                        center_text(d,(W//2,841),first,23,'white',True)
                        center_text(d,(W//2,871),second,23,'white',True)
                    else: center_text(d,(W//2,849),line,22,'white',True)
                    break
            process.stdin.write(im.tobytes())
        process.stdin.close()
        err=process.stderr.read().decode()
        if process.wait() != 0: raise RuntimeError(err[-1500:])
    finally:
        if process.poll() is None: process.kill()
    return destination


if __name__=='__main__':
    import sys
    print(render(sys.argv[1],sys.argv[2]))
