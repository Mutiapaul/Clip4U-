"""Clip4U original storm pilot: action-led 2D stick-cartoon review cut.

The 12 scene beats and dialogue are the same as the original pilot. Characters,
movement and effects are simple original drawings; no reference footage is used.
"""

import bisect
import json
import math
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

from app.production.cartoon_episode import START, VOICE_START
from app.production.cartoon_scene import cue_shape

W,H,FPS=540,960,12
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
COLORS={'ilya':('#303c68','#ad7458','#231e31','#d2a85c'),
        'ren':('#a87839','#b87d5d','#281e2b','#ffe28d'),
        'oris':('#393e62','#ba9784','#aeb7c1','#ab895d'),
        'guard':('#303a49','#71818a','#1a2937','#a7b9ba')}

def mix(a,b,p):return a+(b-a)*max(0,min(1,p))
def ease(p):p=max(0,min(1,p));return p*p*(3-2*p)
def txt(d,xy,s,size=23,fill='white',anchor='mm'):
    d.text(xy,s,font=ImageFont.truetype(BOLD,size),fill=fill,anchor=anchor,stroke_width=1,stroke_fill='#0d1724')

def figure(d,who,x,ground,scale=1,pose='stand',mouth='X',t=0,face='neutral'):
    coat,skin,hair,accent=COLORS[who]
    x=int(x);ground=int(ground);z=scale
    q=lambda a:int(a*z)
    bob=q(2*math.sin(t*4+{'ilya':0,'ren':2,'oris':1,'guard':3}[who]))
    if pose=='kneel':ground+=q(38)
    if pose=='fall':ground+=q(55)
    hy=ground-q(214)+bob
    d.ellipse((x-q(48),ground-q(7),x+q(48),ground+q(5)),fill='#11172a')
    lean=q(15 if pose=='reach' else 31 if pose=='fall' else -8 if pose=='kneel' else 0)
    shoulder=(x+lean,ground-q(145)+bob);hip=(x,ground-q(70)+bob)
    lw=q(6)
    if pose=='kneel':legs=[(x-q(24),ground-q(29)),(x+q(37),ground-q(3))]
    else:legs=[(x-q(26),ground-q(2)),(x+q(25),ground-q(2))]
    for p in legs:d.line((hip,p),fill=coat,width=lw*2)
    d.line((shoulder,hip),fill=coat,width=q(29))
    d.line((shoulder,hip),fill=accent,width=max(2,q(3)))
    arm_left=(x-q(54),ground-q(91)+bob)
    arm_right=(x+q(55),ground-q(99)+bob)
    if pose=='reach':arm_right=(x+q(88),ground-q(149)+bob)
    if pose=='point':arm_right=(x+q(96),ground-q(177)+bob)
    if pose=='catch':arm_right=(x+q(90),ground-q(106)+bob)
    if pose=='push':arm_right=(x+q(81),ground-q(45)+bob)
    if pose=='guard':arm_left=(x-q(98),ground-q(145)+bob)
    if pose=='hug':arm_left=(x-q(80),ground-q(130)+bob);arm_right=(x+q(70),ground-q(122)+bob)
    for p in (arm_left,arm_right):
        d.line((shoulder,p),fill=coat,width=q(12));d.ellipse((p[0]-q(6),p[1]-q(6),p[0]+q(6),p[1]+q(6)),fill=skin)
    d.ellipse((x-q(43)+lean,hy-q(44),x+q(43)+lean,hy+q(44)),fill=skin,outline='#192236',width=max(2,q(3)))
    d.pieslice((x-q(45)+lean,hy-q(49),x+q(45)+lean,hy+q(12)),175,357,fill=hair)
    for i in range(5 if who!='oris' else 3):
        hx=x+lean+q(-32+i*(16 if who!='oris' else 32))
        d.ellipse((hx-q(13),hy-q(53),hx+q(13),hy-q(27)),fill=hair)
    for dx in (-18,18):
        xx=x+lean+q(dx)
        if face=='sad':
            d.arc((xx-q(8),hy-q(2),xx+q(8),hy+q(9)),185,350,fill='#172236',width=max(2,q(3)))
        else:
            d.ellipse((xx-q(7),hy-q(4),xx+q(7),hy+q(7)),fill='white')
            d.ellipse((xx-q(2),hy-q(1),xx+q(3),hy+q(5)),fill='#192236')
        by=hy-q(13)
        d.line((xx-q(9),by+(q(4) if face=='angry' else 0),xx+q(8),by-(q(3) if face=='angry' else 0)),fill=hair,width=max(2,q(3)))
    my=hy+q(20)
    if mouth in ('X','A'):
        if face=='sad':d.arc((x+lean-q(12),my-q(1),x+lean+q(12),my+q(12)),185,355,fill='#5b2739',width=max(2,q(3)))
        elif face=='angry':d.line((x+lean-q(12),my+q(4),x+lean+q(12),my+q(4)),fill='#5b2739',width=max(2,q(3)))
        else:d.arc((x+lean-q(12),my-q(3),x+lean+q(12),my+q(7)),5,175,fill='#5b2739',width=max(2,q(3)))
    else:d.ellipse((x+lean-q(9),my-q(3),x+lean+q(9),my+q(13)),fill='#5b2739')
    if who=='ren':d.polygon([(x-q(32),hy+q(54)),(x+q(27),hy+q(53)),(x+q(39),hy+q(83)),(x-q(18),hy+q(77))],fill='#e6b34f')
    if who=='ilya':d.ellipse((x-q(21),ground-q(124),x-q(11),ground-q(114)),fill='#eac15b')

def bell(d,broken=False,pulse=0):
    d.line((270,80,270,137),fill='#ac9368',width=8)
    d.polygon([(202,145),(338,145),(360,273),(180,273)],fill='#141b2b',outline='#c3a36a',width=6)
    d.ellipse((184,257,356,283),fill='#111b2d',outline='#aa8c61',width=5)
    if pulse:
        for r in (95,117):d.arc((270-r,193-r,270+r,193+r),15,165,fill='#bdd9e0',width=3)
    if broken:
        for p in [[(235,153),(282,220),(251,266)],[(322,154),(283,208),(311,269)]]:d.line(p,fill='#ffd37b',width=5)

def hall(d,t,scene):
    d.rectangle((0,0,W,H),fill='#162542' if scene!=11 else '#50637a')
    d.ellipse((98,121,442,632),fill='#254363' if scene!=11 else '#dcae72',outline='#bb9964',width=13)
    d.rectangle((103,331,437,700),fill='#254363' if scene!=11 else '#dcae72')
    for x in (0,478):
        d.rectangle((x,103,x+62,748),fill='#756d6b',outline='#c4ac8b',width=5)
        d.rectangle((x-6,99,x+68,127),fill='#c5a779')
    bell(d,scene==10 and t-START[scene]>6,scene in (1,6,10))
    d.polygon([(0,739),(W,739),(W,H),(0,H)],fill='#443943')
    for y in (768,849,932):d.line((0,y,W,y),fill='#71606a',width=3)
    d.line((270,740,100,H),fill='#725f55',width=3);d.line((270,740,440,H),fill='#725f55',width=3)
    if scene>=8 and scene<11:
        for i in range(38):
            x=(i*79+int(t*45))%540;y=(i*149+int(t*120))%620+90
            d.line((x,y,x-3,y+14),fill='#7fa4b5',width=2)
    # Practical amber pools give the actors a reason to appear against the dark room.
    for x in (86,454):
        d.ellipse((x-14,544,x+14,572),fill='#f8c66a')
        d.polygon([(x-5,545),(x,523+int(3*math.sin(t*7+x))),(x+5,545)],fill='#ffe3a0')

def lantern(d,x,y,t,lit=True):
    if lit:
        r=23+3*math.sin(t*9);d.ellipse((x-r,y-r,x+r,y+r),fill='#a48455')
    d.rounded_rectangle((x-18,y-25,x+18,y+25),radius=5,fill='#243850',outline='#cfa566',width=3)
    d.polygon([(x-12,y-18),(x+12,y-18),(x+11,y+18),(x-11,y+18)],fill='#f5d478' if lit else '#586879')

def vial(d,x,y,glow=False):
    d.rounded_rectangle((x-10,y-20,x+10,y+20),radius=4,fill='#aec5d0',outline='#f2dfb7',width=2)
    d.rectangle((x-7,y-27,x+7,y-20),fill='#9b7152')
    if glow:
        for r in (19,33):d.arc((x-r,y-r,x+r,y+r),15,165,fill='#f8ca63',width=2)

def wing(d,x,y,t,strength):
    for i in range(8):
        path=[]
        for j in range(20):
            u=j/19
            path.append((x+int((45+145*u)*strength*u),y-int((60+i*18)*u+16*math.sin(t*4+i+u*6))))
        d.line(path,fill='#ffe596' if i%2 else '#d89b41',width=4)

def frame(t,spoken):
    scene=min(11,bisect.bisect_right(START,t)-1);u=t-START[scene]
    im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im);hall(d,t,scene)
    mouths={v:'X' for v in COLORS}
    for _,at,duration,who,_,cues in spoken:
        if at<=t<at+duration:mouths[who]=cue_shape(cues,t-at)
    f=lambda who,x,y=743,s=1,pose='stand',face='neutral':figure(d,who,x,y,s,pose,mouths[who],t,face)
    if scene==0:
        ren_x=mix(360,280,ease(u/6));f('ilya',mix(115,192,ease(u/7)),pose='catch');f('ren',ren_x,768,.72,'fall' if u>4 else 'stand')
        lantern(d,ren_x+36,630+min(60,u*9),t,u<3)
        if u>7:f('oris',453)
    elif scene==1:
        f('oris',420,pose='point');f('ren',267,760,.72,'fall' if u>4 else 'stand');f('ilya',115,pose='point',face='angry')
        lantern(d,320,641,t,False)
        if u>5:
            txt(d,(278,507),'×',70,'#e3be75')
    elif scene==2:
        for x in (50,83,460,490):
            d.ellipse((x-13,512,x+13,539),fill='#64617b');d.polygon([(x-15,540),(x+15,540),(x+26,730),(x-26,730)],fill='#414358')
        f('ren',267,760,.7,'fall');f('ilya',mix(126,230,ease(u/9)),pose='reach',face='sad');f('guard',mix(465,325,ease(u/5)),pose='guard')
        if u>6:d.ellipse((275,555+int((u-6)*21),285,570+int((u-6)*21)),fill='#9ec9e0')
    elif scene==3:
        f('ilya',182,770,1,'kneel');f('oris',408,pose='point');f('ren',55,760,.7,'fall')
        d.rounded_rectangle((175,632,234,690),radius=7,fill='#75543e',outline='#d2a55f',width=4)
        if u>5:vial(d,210,630)
    elif scene==4:
        f('ilya',192,pose='reach',face='angry');f('oris',425,pose='point')
        vial(d,280,566,u>5);dy=360+int(min(u,5)*30)
        d.ellipse((271,dy-15,289,dy+15),fill='#f5d676' if u>5 else '#a9d8e3')
        if u>6:wing(d,250,610,t,(u-6)/8)
    elif scene==5:
        gx=mix(475,265,ease(u/5));f('guard',gx,pose='point');f('ilya',155,pose='reach');f('oris',480,755,.7)
        d.line((gx-50,545,gx+38,491),fill='#d7e0dd',width=8)
        if u<5:
            d.line((215,544,215,620),fill='#caaa6d',width=3);vial(d,216,635)
        else:vial(d,mix(218,400,ease((u-5)/6)),mix(635,722,ease((u-5)/6)))
    elif scene==6:
        f('ren',273,781,.77,'fall');f('ilya',107,pose='reach',face='sad');f('oris',440,pose='point');f('guard',180,760,.7,'guard')
        lantern(d,325,679,t,u<3)
    elif scene==7:
        f('ren',340,775,.75,'push');f('ilya',115,pose='reach',face='sad')
        lantern(d,mix(350,208,ease(u/8)),692,t,True);vial(d,175,705)
        if u>8: d.ellipse((193,685,263,733),outline='#f2d68d',width=3)
    elif scene==8:
        f('ilya',210,pose='reach');f('ren',450,775,.75,'fall')
        vial(d,267,657,True);dy=mix(526,648,ease(u/6));d.ellipse((262,dy-9,272,dy+9),fill='#b5d9e5')
        if u>5:wing(d,229,594,t,ease((u-5)/7))
    elif scene==9:
        f('ilya',210,pose='point',face='angry');wing(d,214,597,t,1)
        gx=mix(470,307,ease(u/7));f('guard',gx,pose='point')
        d.line((gx-35,525,gx+42,484),fill='#d5e2e5',width=8)
        if u>7:
            for r in range(3):d.arc((gx-55-r*16,499-r*15,gx+55+r*16,720+r*15),20,160,fill='#8bd0e3',width=4)
    elif scene==10:
        if u<5:
            f('ilya',180,pose='reach');f('ren',330,770,.75,'fall');f('oris',460,770,.7)
            vial(d,230,584,True)
        else:
            f('ilya',mix(160,245,ease((u-5)/5)),pose='hug');f('ren',mix(350,285,ease((u-5)/5)),770,.75,'hug')
            if u<9:f('oris',mix(450,550,ease((u-5)/4)),770,.7,'fall')
            for x in range(110,470,65):d.line((x,290+int(u*4),x-5,319+int(u*4)),fill='#b2d7e5',width=3)
    else:
        f('ilya',220,pose='reach');f('ren',310,767,.75,'stand');lantern(d,357,632,t)
        for i in range(6):
            x=54+i*86;y=369+i%2*47
            d.polygon([(x-11,y),(x+11,y),(x+15,y+30),(x-15,y+30)],fill='#19283b',outline='#ffe4a0',width=2)
    # Motivated shot changes: wide geography, medium action, then a held reaction.
    pace=os.environ.get('CLIP4U_PACE','measured')
    interval={'measured':4.0,'fast':1.85,'rapid':1.25}.get(pace,4.0)
    if scene in (6,8):interval=4.0  # Hold the grief and magic reveal.
    shot=int(u/interval)%3
    zoom=(1,1.27,1.53)[shot]
    targets={0:(270,530),1:(270,530),2:(210 if u<7 else 330,540),
             3:(185,560),4:(270,530),5:(340,560),6:(270 if u<6 else 120,550),
             7:(240,610),8:(225,570),9:(255,560),10:(260,565),11:(265,545)}
    if zoom>1:
        cx,cy=targets[scene]
        cx+=9*math.sin((u%interval)/interval*math.pi)
        zoom+=.045*(u%interval)/interval
        cw=W/zoom;ch=H/zoom
        left=max(0,min(W-cw,cx-cw/2));top=max(0,min(H-ch,cy-ch/2))
        im=im.crop((int(left),int(top),int(left+cw),int(top+ch))).resize((W,H),Image.Resampling.BICUBIC)
    # Soft edge falloff and a warm hanging bulb add depth without reference assets.
    if not hasattr(frame,'shade'):
        shade=Image.new('L',(W,H),100);sd=ImageDraw.Draw(shade)
        sd.ellipse((-90,-230,W+90,H+180),fill=242)
        frame.shade=shade.filter(ImageFilter.GaussianBlur(95))
    darkness=Image.new('RGB',(W,H),'#0a0b1b')
    im=Image.composite(im,darkness,frame.shade)
    d=ImageDraw.Draw(im)
    d.ellipse((244,25,296,80),fill='#f8d990')
    d.ellipse((257,35,283,72),fill='#fff1c0')
    d.rounded_rectangle((19,18,119,55),radius=10,fill='#0b192c',outline='#19cbb7',width=2)
    txt(d,(69,37),'Clip4U',16,'#21d5bc')
    active=next(((who,line) for _,at,duration,who,line,_ in spoken if at<=t<at+duration),None)
    if active:
        d.rounded_rectangle((20,803,520,911),radius=13,fill='#0c172b',outline='#a68b61',width=3)
        txt(d,(270,829),active[0].upper(),16,'#e8bf77')
        words=active[1].split();mid=len(words)//2
        if len(active[1])>29:
            txt(d,(270,861),' '.join(words[:mid]),19)
            txt(d,(270,889),' '.join(words[mid:]),19)
        else:txt(d,(270,872),active[1],20)
    if scene==11 and u>10:txt(d,(270,930),'THE GIRL WHO STOLE THE STORM • PART 1',13,'#f4d189')
    return im

def render(root,dest,seconds=150):
    root=Path(root);cache={v['id']:v for p in (root/'generated/cache').glob('*.json') if (v:=json.loads(p.read_text())).get('id') in VOICE_START}
    if set(cache)!=set(VOICE_START):raise RuntimeError('Missing original voice or mouth cues')
    spoken=[(k,VOICE_START[k],cache[k]['durationMs']/1000,cache[k]['speaker'],cache[k]['text'],cache[k]['mouthCues']) for k in VOICE_START]
    args=[];filters=[];mixers=[]
    for i,(key,at,*_) in enumerate(spoken,1):
        args+=['-i',str(root/'voice'/f'{key}.wav')]
        delay=int(at*1000);filters.append(f'[{i}:a]adelay={delay}|{delay}[v{i}]');mixers.append(f'[v{i}]')
    filters.append(''.join(mixers)+f'amix=inputs={len(spoken)}:duration=longest:normalize=0,apad=whole_dur={seconds}[aout]')
    cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0',*args,
         '-filter_complex',';'.join(filters),'-map','0:v','-map','[aout]','-vf','fps=24,scale=720:1280','-t',str(seconds),'-c:v','libx264','-preset','ultrafast','-crf','28','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(dest)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for i in range(seconds*FPS):
            p.stdin.write(frame(i/FPS,spoken).tobytes())
            if i%(20*FPS)==0:print(f'{i//FPS}/{seconds}s',flush=True)
        p.stdin.close();err=p.stderr.read().decode()
        if p.wait()!=0:raise RuntimeError(err[-3000:])
    finally:
        if p.poll() is None:p.kill()

if __name__=='__main__':render(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 150)
