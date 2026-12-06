"""Render the original 12-scene storm pilot as a voiced 2D cartoon review cut."""

import bisect
import json
import math
import subprocess
from pathlib import Path

from PIL import ImageDraw

from app.production.cartoon_scene import W, H, actor, center_text, cue_shape, font, palace

FPS = 12  # Animated on twos, encoded at 24fps.
START = [0, 10, 22, 34, 46, 58, 70, 82, 94, 107, 122, 137]
END = START[1:] + [150]
ACTION = [
    'They stole the thunder. Then they came for her brother.',
    'The bell stole Ren’s voice.',
    'The court looked away. Ilya did not.',
    'Oris demands the satchel. Ilya reveals her mother’s empty vial.',
    'One drop of rain refused to fall.',
    'The guard cut the chain. The vial fell.',
    'Ren’s light was going out.',
    'Ren sent the lantern back to Ilya.',
    'A tear woke the storm.',
    'The storm was never the crown’s.',
    'The bell broke. Ren could speak again.',
    'Six bells remained. They would free them all.',
]
VOICE_START = {
    's2a': 12.3, 's2b': 16.0, 's3a': 27.2, 's4a': 42.2,
    's5a': 49.8, 's5b': 54.0, 's8a': 88.0,
    's10a': 114.0, 's11a': 130.0, 's12a': 142.0,
}


def text_lines(draw, message, y, size=21, color='#fff3dd'):
    words, lines, current = message.split(), [], ''
    for word in words:
        test=(current+' '+word).strip()
        if len(test)>34:
            lines.append(current);current=word
        else: current=test
    if current: lines.append(current)
    for i, line in enumerate(lines[:3]):
        center_text(draw,(W//2,y+i*(size+8)),line,size,color,True,1)


def raindrops(draw, t, intensity=1):
    for i in range(28*intensity):
        x=(i*137+int(t*64))%W
        y=(i*239+int(t*110))%690+45
        draw.line((x,y,x-3,y+12),fill='#7192af',width=2)


def lantern(draw, x, y, t, lit=True):
    glow='#f7d27d' if lit else '#5b6880'
    if lit:
        r=26+int(math.sin(t*8)*3)
        draw.ellipse((x-r,y-r,x+r,y+r),fill='#a78252')
    draw.rounded_rectangle((x-22,y-34,x+22,y+28),radius=7,fill='#25364b',outline='#e0ad65',width=4)
    draw.polygon([(x-15,y-28),(x+15,y-28),(x+13,y+17),(x-13,y+17)],fill=glow)
    draw.arc((x-12,y-51,x+12,y-21),180,360,fill='#b5905f',width=4)


def vial(draw,x,y,t,glow=False):
    draw.rounded_rectangle((x-12,y-23,x+12,y+20),radius=5,fill='#b8cbd7',outline='#eef1db',width=3)
    draw.rectangle((x-8,y-29,x+8,y-21),fill='#8d6f52')
    if glow:
        for i in range(8):
            a=i*math.tau/8+t
            xx=x+math.cos(a)*30; yy=y+math.sin(a)*30
            draw.ellipse((xx-3,yy-3,xx+3,yy+3),fill='#f8d165')


def wing(draw, x, y, t, strength=1):
    for j in range(7):
        points=[]
        for k in range(13):
            u=k/12
            px=x+int((60+90*u+25*math.sin(t*3+j))*strength*u)
            py=y-int((150+90*j/7)*u+25*math.sin(u*math.pi*2+t+j))
            points.append((px,py))
        draw.line(points,fill='#f7cb61' if j%2 else '#fff0a5',width=4 if j<3 else 2)
    for i in range(13):
        a=i*math.tau/13+t*2
        xx=x+int(math.cos(a)*125*strength); yy=y-110+int(math.sin(a)*130*strength)
        draw.ellipse((xx-3,yy-3,xx+3,yy+3),fill='#ffdb65')


def story_insert(draw, scene, local, t):
    """Simple animated cutaways for the exact action beats in the pilot script."""
    x, y = 270, 390
    if scene == 0:
        # The court falls silent as the lantern goes out.
        if local < 4:
            draw.arc((148,285,392,525),190,350,fill='#80b5d4',width=3)
        else:
            lantern(draw,x,y,t,local<6)
            draw.line((x-78,y-88,x+77,y-88),fill='#7e8f9c',width=3)
    elif scene == 1:
        if local > 8:
            draw.ellipse((x-47,y-42,x+47,y+42),outline='#e5c77d',width=4)
            draw.line((x-48,y+45,x+49,y-45),fill='#e4c670',width=7)
    elif scene == 2:
        if local < 5:
            for px in (195,270,345):
                draw.ellipse((px-17,377,px+17,412),fill='#495467')
                draw.polygon([(px-27,413),(px+27,413),(px+32,477),(px-32,477)],fill='#353b4e')
        else:
            draw.ellipse((260,368+int(local*5),278,394+int(local*5)),fill='#a9d7e8')
            draw.rectangle((178,515,187,606),fill='#5f6670')
            draw.polygon([(177,516),(211,493),(218,505),(184,526)],fill='#a8adb1')
    elif scene == 3:
        draw.rounded_rectangle((174,391,368,470),radius=13,fill='#745a3f',outline='#e0b776',width=5)
        draw.line((199,394,346,466),fill='#d5a865',width=4)
        if local>5:vial(draw,x,422,t)
    elif scene == 4:
        vial(draw,x,526,t,local>6)
        drop_y=385+int(min(local,5)*22)
        draw.ellipse((x-11,drop_y-17,x+11,drop_y+17),fill='#f9d570' if local>5 else '#91cfe8')
        if local>5:
            for r in (32,57,83):draw.arc((x-r,drop_y-r,x+r,drop_y+r),210,330,fill='#f3c765',width=2)
    elif scene == 5:
        blade_x=int(120+min(local,7)*38)
        draw.line((blade_x-60,425,blade_x+80,510),fill='#e6d9c1',width=9)
        draw.line((269,410,269,490),fill='#d1a663' if local<5 else '#536070',width=4)
        if local>5:vial(draw,int(280+min(local-5,5)*33),int(510+min(local-5,5)*15),t)
    elif scene == 6:
        lantern(draw,x,490,t,local<4)
        for px in (194,343):draw.rectangle((px,330,px+15,568),fill='#7b8290')
        if local>6:draw.line((160,374,390,588),fill='#b5a1a3',width=3)
    elif scene == 7:
        px=int(140+min(local,8)*32)
        lantern(draw,px,502,t,True)
        vial(draw,418,526,t)
        if local>7:
            draw.arc((193,401,350,559),200,340,fill='#c7d2b9',width=4)
    elif scene == 8:
        vial(draw,x,536,t,True)
        yy=331+int(min(local,7)*27)
        draw.ellipse((x-8,yy-11,x+8,yy+11),fill='#a8dcec')
        if local>5:wing(draw,265,597,t,(local-5)/8)
    elif scene == 9:
        wing(draw,255,570,t,1)
        p=min(local/7,1)
        draw.line((340,525,340-160*p,530-224*p),fill='#c6d7df',width=10)
        if local>7:
            for px in (138,415):
                draw.rectangle((px-24,470,px+24,589),fill='#556272')
                for ry in (479,512,546):draw.arc((px-34,ry-28,px+34,ry+28),0,180,fill='#83bed0',width=4)
    elif scene == 10:
        draw.line((x-94,345,x+72,495),fill='#ecc476',width=5)
        draw.line((x+75,360,x-64,485),fill='#ecc476',width=5)
        if local>6:
            for px in range(170,372,20):
                draw.line((px,340,px,383),fill='#add9e7',width=2)
            draw.arc((216,467,324,586),18,161,fill='#e9b580',width=11)
    elif scene == 11:
        draw.rectangle((111,350,430,602),fill='#d9b979')
        for i in range(6):
            px=143+i*50;py=405+(i%2)*50
            draw.polygon([(px-11,py),(px+11,py),(px+17,py+34),(px-17,py+34)],fill='#223049',outline='#78603a',width=2)


def drawn_frame(t, spoken):
    scene=min(11,bisect.bisect_right(START,t)-1)
    local=t-START[scene]
    im=palace(t)
    d=ImageDraw.Draw(im)
    if scene in (0,2,4,5,6,7,8,9,10,11):raindrops(d,t,1 if scene<8 else 2)
    focus=None
    if scene==1: focus='ilya' if local<5 else 'oris' if local<9 else 'ren'
    elif scene==2: focus='ren' if local>6 else 'ilya'
    elif scene==3: focus='oris' if local>6 else 'ilya'
    elif scene==4: focus='ilya' if local>5 else 'oris'
    elif scene==6: focus='ilya' if local>5 else 'ren'
    elif scene==7: focus='ren' if local<5 else 'ilya'
    elif scene==8: focus='ilya'
    elif scene==9: focus='ilya'
    elif scene==10: focus='ren' if local>7 else 'ilya'
    elif scene==11: focus='ilya' if local<8 else None
    if local<2 and scene not in (1,8,9):focus=None
    mouth={who:'X' for who in ('ilya','ren','oris')}
    for key, start, duration, who, line, cues in spoken:
        if start<=t<start+duration:
            mouth[who]=cue_shape(cues,t-start)
    if focus is None:
        actor(im,'ilya',104,742,.76,t,mouth['ilya'],'angry' if scene in (1,3,4,9) else 'sad' if scene in (6,7) else 'neutral')
        actor(im,'ren',265,775,.54,t,mouth['ren'],'sad' if scene<10 else 'happy')
        actor(im,'oris',440,742,.75,t,mouth['oris'],'smug')
    else:
        d.rectangle((0,302,W,780),fill='#131e34')
        d.arc((-210,235,750,980),225,320,fill='#a28255',width=7)
        actor(im,focus,270,893,1.59,t,mouth[focus],
              'angry' if focus=='ilya' and scene in (1,4,9) else 'sad' if focus=='ren' else 'neutral')
    d=ImageDraw.Draw(im)
    # Cutaway inserts show the planned actions without changing dialogue or order.
    if local < 4.2 or scene in (5,8,9):
        d.rounded_rectangle((105,288,435,635),radius=18,fill='#101d32',outline='#a78b61',width=3)
        story_insert(d,scene,local,t)
    if scene in (0,6,7,10):lantern(d,426 if focus else 257,730 if focus else 665,t,scene in (0,7,10) and scene!=0)
    if scene in (3,4,5,7,8,10):vial(d,114 if focus else 180,738 if focus else 687,t,scene>=4 and scene not in (5,7))
    if scene in (8,9):wing(d,355 if focus else 190,658,t,.8 if scene==8 else 1.2)
    if scene==9:
        for x in (75,455):
            d.arc((x-35,645,x+35,750),10,170,fill='#9bd5e2',width=5)
    if scene==10 and local>6:
        d.line((190,155,322,256),fill='#f9c978',width=5)
        d.line((310,161,215,257),fill='#f9c978',width=4)
    if scene==11 and local>8:
        for i in range(6):
            x=46+i*90; y=230+(i%2)*30
            d.polygon([(x-15,y),(x+15,y),(x+23,y+42),(x-23,y+42)],fill='#172337',outline='#d5b471',width=2)
    d.rounded_rectangle((16,20,113,57),radius=11,fill='#0b1c2b',outline='#26cbb8',width=2)
    center_text(d,(65,39),'Clip4U',17,'#21d5bc',True)
    d.text((W//2,96),'THE GIRL WHO STOLE THE STORM',font=font(14,True),fill='#f1d9ad',anchor='mm')
    active=next(((who,line) for _,start,duration,who,line,_ in spoken if start<=t<start+duration),None)
    d.rounded_rectangle((18,786,W-18,908),radius=14,fill='#0b1628',outline='#987c55',width=2)
    if active:
        center_text(d,(W//2,811),active[0].upper(),16,'#dfbc72',True)
        text_lines(d,active[1],843,22,'#ffffff')
    else:
        text_lines(d,ACTION[scene],834,19)
    if scene==11 and local>10: center_text(d,(W//2,932),'PART 1  •  CLIP4U',15,'#f7d079',True)
    return im


def render(root, output):
    root, output=Path(root),Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    voice_dir=root/'voice'; cache_dir=root/'generated/cache'
    cache={v['id']:v for p in cache_dir.glob('*.json') if (v:=json.loads(p.read_text())).get('id') in VOICE_START}
    if set(cache)!=set(VOICE_START):raise RuntimeError('Voice and mouth files are incomplete')
    spoken=[(key,VOICE_START[key],cache[key]['durationMs']/1000,cache[key]['speaker'],cache[key]['text'],cache[key]['mouthCues']) for key in VOICE_START]
    input_args=[];filters=[];mix=[]
    for i,(key,start,*_) in enumerate(spoken,1):
        input_args+=['-i',str(voice_dir/f'{key}.wav')]
        delay=int(start*1000)
        filters.append(f'[{i}:a]adelay={delay}|{delay}[v{i}]')
        mix.append(f'[v{i}]')
    filters.append(''.join(mix)+f'amix=inputs={len(spoken)}:duration=longest:normalize=0,apad=whole_dur=150[aout]')
    cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y',
         '-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0',
         *input_args,'-filter_complex',';'.join(filters),'-map','0:v','-map','[aout]',
         '-vf','fps=24,scale=720:1280','-t','150','-c:v','libx264','-preset','ultrafast','-crf','26',
         '-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(output)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for frame in range(150*FPS):
            p.stdin.write(drawn_frame(frame/FPS,spoken).tobytes())
            if frame%(20*FPS)==0: print(f'{frame//FPS}/150 seconds',flush=True)
        p.stdin.close();err=p.stderr.read().decode()
        if p.wait()!=0:raise RuntimeError(err[-2000:])
    finally:
        if p.poll() is None:p.kill()
    return output


if __name__=='__main__':
    import sys
    print(render(sys.argv[1],sys.argv[2]))
