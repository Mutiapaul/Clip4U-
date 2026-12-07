"""Original 40-second Clip4U illustrated explainer, with timed cartoon dialogue."""
import bisect
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter

W,H,FPS,DURATION=540,960,30,40
START=[0,4,8,13,18,22,26,34]
VOICE={'n1':.35,'n2':4.5,'n3':8.5,'n4':13.4,'n5':18.3,'h1':22.6,'n6':26.3,'n7':34.2}
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def txt(d,xy,s,size=22,color='white',anchor='mm'):
 d.text(xy,s,font=ImageFont.truetype(BOLD,size),fill=color,anchor=anchor,stroke_width=2,stroke_fill='#13141c')
def lerp(a,b,u):return a+(b-a)*max(0,min(1,u))
def ease(u):u=max(0,min(1,u));return u*u*(3-2*u)
def mouth(cues,t):
 ms=int(t*1000)
 return next((x['shape'] for x in cues if x['startMs']<=ms<x['endMs']),'X')

def workshop(d,t):
 d.rectangle((0,0,W,H),fill='#17201f')
 for y in range(0,673):
  k=y/673;d.line((0,y,W,y),fill=(int(15+13*k),int(20+16*k),int(19+14*k)))
 d.rectangle((0,510,W,680),fill='#1c2826')
 for y in (518,582,642):d.line((0,y,W,y),fill='#3d5147',width=3)
 d.polygon([(0,673),(W,673),(W,H),(0,H)],fill='#47352b')
 for y in range(710,H,61):d.line((0,y,W,y),fill='#7e5a40',width=3)
 d.ellipse((-75,700,615,1030),fill='#573b2d',outline='#c79861',width=18)
 d.ellipse((13,739,527,970),outline='#e6b678',width=15)
 d.ellipse((60,775,485,954),outline='#bd8553',width=6)
 # Warm overhead cone, the main light source in the reference's stage-like setup.
 d.polygon([(264,151),(213,151),(-70,790),(610,790),(320,151)],fill='#3f3727')
 d.ellipse((-60,705,605,1010),outline='#e0ad6b',width=5)
 for x,y in ((40,270),(95,375),(464,326),(410,198),(330,580)):
  a=2+int(abs(math.sin(t*.8+x))*2)
  d.ellipse((x-a,y-a,x+a,y+a),fill='#a89b79')
 d.line((270,0,270,108),fill='#363431',width=5)
 d.ellipse((225,84,315,190),fill='#735e38')
 d.ellipse((239,99,301,173),fill='#fce3a7')
 d.ellipse((255,113,285,150),fill='#fff4ce')
 for x in (50,490):
  d.ellipse((x-10,524,x+10,548),fill='#e6aa59')
  d.line((x,548,x-25,663),fill='#836249',width=4)

def ball(d,x,y,r=13,glow=False):
 d.ellipse((x-r,y-r,x+r,y+r),fill='#b7c5c8',outline='#eff4e8',width=3)
 d.ellipse((x-r+4,y-r+4,x-r+9,y-r+9),fill='#ffffff')
 if glow:
  for rr in (26,43):d.arc((x-rr,y-rr,x+rr,y+rr),210,330,fill='#f9d272',width=3)

def plate(d,x,y):
 d.ellipse((x-47,y-11,x+47,y+15),fill='#78858a',outline='#d9ded2',width=4)
 d.arc((x-36,y-9,x+36,y+12),0,180,fill='#e2e5d4',width=2)

def inventor(d,x=270,y=734,t=0,pose='sit',face='thinking',shape='X',jolt=0):
 x+=int(3*math.sin(t*1.7))
 bob=int(math.sin(t*3)*5)
 d.ellipse((x-68,y-7,x+72,y+13),fill='#332b29')
 if pose=='sit':
  d.rectangle((x-70,y-135,x+70,y-116),fill='#8c6949');d.line((x-55,y-120,x-63,y+2),fill='#5c4033',width=9);d.line((x+55,y-120,x+63,y+2),fill='#5c4033',width=9)
  d.line((x-45,y-60,x-75,y+3),fill='#282632',width=15);d.line((x+42,y-60,x+70,y+3),fill='#282632',width=15)
 else:
  stride=13*math.sin(t*9) if pose=='walk' else 0
  d.line((x-24,y-66,x-34+stride,y+4),fill='#272632',width=14);d.line((x+20,y-66,x+39-stride,y+4),fill='#272632',width=14)
 d.rounded_rectangle((x-48,y-239+bob,x+51,y-65+bob),radius=42,fill='#345878',outline='#271c1b',width=9)
 d.rounded_rectangle((x-34,y-225+bob,x-18,y-86+bob),radius=8,fill='#426889')
 hy=y-297+bob
 d.ellipse((x-77,hy-75,x+77,hy+73),fill='#392820')
 d.ellipse((x-69,hy-65,x+69,hy+65),fill='#f0d6bb',outline='#654633',width=3)
 d.pieslice((x-74,hy-78,x+74,hy+20),178,351,fill='#463024')
 d.arc((x-73,hy-76,x+73,hy+10),181,348,fill='#866043',width=3)
 for dx in (-28,28):
  if face=='sleep':d.arc((x+dx-15,hy-6,x+dx+15,hy+12),185,350,fill='#453035',width=5)
  else:
   d.ellipse((x+dx-12,hy-5,x+dx+12,hy+12),fill='#fff5e4')
   d.ellipse((x+dx-4,hy-3,x+dx+5,hy+9),fill='#302730')
  d.line((x+dx-18,hy-20,x+dx+16,hy-25 if face=='thinking' else hy-18),fill='#3c292a',width=7)
 if shape not in ('X','A') or face=='surprised':d.ellipse((x-10,hy+29,x+10,hy+47),fill='#6b3b41')
 elif face=='thinking':d.line((x-12,hy+35,x+13,hy+35),fill='#6b3b41',width=3)
 else:d.arc((x-13,hy+28,x+13,hy+44),10,170,fill='#6b3b41',width=4)
 d.arc((x-59,hy-50,x+59,hy+58),20,98,fill='#fff3dc',width=2)
 # Coherent arm movement: released right hand drops when sleep takes over.
 sway=5*math.sin(t*2.6)
 left=(x-90+sway,y-176+3*math.cos(t*2.6));right=(x+94-sway,y-173-3*math.cos(t*2.6))
 if pose=='write':left=(x-104,y-97);right=(x+100,y-110)
 if face=='sleep':right=(x+90,y-130)
 if jolt:
  left=(lerp(left[0],x-119,jolt),lerp(left[1],y-240,jolt))
  right=(lerp(right[0],x+115,jolt),lerp(right[1],y-252,jolt))
 for p in (left,right):
  d.line((x+( -40 if p==left else 40),y-180,p[0],p[1]),fill='#2b292f',width=11)
  d.ellipse((p[0]-10,p[1]-10,p[0]+10,p[1]+10),fill='#f0d3b4')
 return left,right

def frame(t,spoken):
 scene=min(7,bisect.bisect_right(START,t)-1);u=t-START[scene]
 im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
 workshop(d,t)
 active=next(((key,who,line,cues,t-at,words) for key,at,duration,who,line,cues,words in spoken if at<=t<at+duration),None)
 shape=mouth(active[3],active[4]) if active and active[1]=='inventor' else 'X'
 if scene==0:
  d.rounded_rectangle((105,688,433,728),radius=8,fill='#966b49')
  for i in range(3):
   px=118+i*99;d.rectangle((px,656,px+70,700),fill='#e7d5af');d.line((px+6,681,px+63,669),fill='#536a66',width=3)
  inventor(d,250,736,t,pose='sit',face='thinking')
 elif scene==1:
  arrival=ease(u/1.4)
  inventor(d,int(lerp(180,270,arrival)),744,t,pose='walk' if u<1.4 else 'sit',face='thinking')
  d.rounded_rectangle((66,666,153,684),radius=5,fill='#8a6447');d.line((87,684,80,778),fill='#6c493a',width=6)
  plate(d,115,754);plate(d,432,754)
 elif scene==2:
  plate(d,113,759);plate(d,427,759)
  inventor(d,270,747,t,pose='sit',face='thinking')
  ball(d,172,563+3*math.sin(t*2));ball(d,367,563+3*math.sin(t*2+.4))
  if u>2:
   d.line((160,585,123,712),fill='#b2d2d4',width=4)
 elif scene==3:
  inventor(d,270,761,t,pose='sit',face='sleep')
  plate(d,427,760);ball(d,367,lerp(570,620,ease(u/5)))
  # Translucent cutaway: the moment between waking and sleep.
  d.ellipse((135,205,405,443),fill='#174d67',outline='#86c4d5',width=5)
  d.ellipse((174,236,366,412),fill='#44739a',outline='#b8d8de',width=3)
  d.arc((214,278,326,370),195,335,fill='#e9b9ad',width=15)
  d.ellipse((249,292,290,347),fill='#cc8995')
  for i in range(7):
   x=88+i*60;y=488+int(22*math.sin(t*3+i))
   d.ellipse((x-9,y-9,x+9,y+9),fill='#7db5bd',outline='#d3e7c8',width=2)
   if i:d.line((x-55,y+13,x-12,y),fill='#bcd989',width=3)
 elif scene==4:
  plate(d,427,760);plate(d,115,760)
  reaction=ease((u-1.8)/.5)
  inventor(d,268,746-int(reaction*15),t,pose='sit',face='surprised' if u>2 else 'sleep',jolt=reaction)
  y=lerp(575,748,ease(u/1.9));ball(d,367,y,glow=u>1.8)
  if u>1.8:
   for r in (26,49,75):d.arc((367-r,750-r/3,367+r,750+r/3),5,175,fill='#f2d38a',width=4)
   txt(d,(371,677),'CLANG!',28,'#f6d17c')
 elif scene==5:
  d.rounded_rectangle((63,684,474,714),radius=8,fill='#8d684a')
  d.rectangle((150,630,387,692),fill='#ebdcbd',outline='#c1a37c',width=4)
  inventor(d,260,751,t,pose='write',face='surprised' if u<1 else 'thinking',shape=shape)
  if u>1:d.line((190,660,lerp(205,350,ease((u-1)/2)),660),fill='#3e7a87',width=4)
  if u>1:
   pencil_x=lerp(205,350,ease((u-1)/2));d.line((pencil_x,642,pencil_x-4,662),fill='#332e32',width=5)
 elif scene==6:
  for y in range(140,820):
   k=(y-140)/680;d.line((30,y,510,y),fill=(int(13+25*k),int(51+26*k),int(68+39*k)))
  for i in range(22):
   x=78+(i*79)%400
   y=210+((i*113+u*21)%505)
   radius=2+(i%3)
   d.ellipse((x-radius,y-radius,x+radius,y+radius),fill='#688ba5')
  d.line((68,147,68,814),fill='#a2cbd2',width=3)
  for j,(name,yy) in enumerate([('AWAKE',250),('SLEEP ONSET',465),('DEEP SLEEP',680)]):
   d.line((56,yy,480,yy),fill='#7995a2',width=2)
   txt(d,(154,yy-25),name,18,'#e5e0cb')
  for i in range(43):
   x=85+i*9; y=290+int(28*math.sin(i*.59+t*1.4)*(1+i/100))
   d.ellipse((x-3,y-3,x+3,y+3),fill='#8bd1dc')
  for i in range(27):
   x=95+i*14;y=505+int(19*math.sin(i*.36+t*.6))
   d.ellipse((x-3,y-3,x+3,y+3),fill='#ecba86')
  travel=ease(u/8)
  hx=260+25*math.sin(u*.8)
  hy=lerp(347,507,travel)
  d.ellipse((hx-42,hy-42,hx+42,hy+42),fill='#f0d6bb',outline='#342928',width=6)
  d.rounded_rectangle((hx-31,hy+37,hx+31,hy+142),radius=18,fill='#345878',outline='#342928',width=5)
  d.ellipse((hx+42,hy-5,hx+52,hy+5),fill='#f1d8a7')
  pointer_x=85+(u*46)%390
  pointer_y=290+28*math.sin(((pointer_x-85)/9)*.59+t*1.4)
  d.ellipse((pointer_x-9,pointer_y-9,pointer_x+9,pointer_y+9),fill='#fff0b5',outline='#d6a65c',width=3)
 else:
  inventor(d,250,751,t,pose='write',face='thinking')
  d.ellipse((385,356,468,462),fill='#fff0ab',outline='#c69b59',width=6)
  d.line((426,455,426,487),fill='#d5ac65',width=8)
  for i in range(4):d.line((420+i*5,492,420+i*5,504),fill='#d5ac65',width=3)
  d.rectangle((102,696,374,727),fill='#eeddb7')
  # His sketch joins unrelated ideas; an original visual payoff.
  for k,(x,y,label) in enumerate(((96,218,'WHEEL'),(349,246,'MAGNET'),(155,390,'CART'))):
   d.rectangle((x,y,x+105,y+72),fill='#e4c799',outline='#8c6545',width=3)
   txt(d,(x+52,y+35),label,14,'#342b28')
  d.line((195,258,348,280),fill='#bc7850',width=4)
  d.line((396,321,231,400),fill='#bc7850',width=4)
 # A continuous camera path replaces abrupt jump-zooms within a scene.
 pace=os.environ.get('CLIP4U_PACE','fast')
 extent={'measured':.7,'fast':1.,'rapid':1.2}.get(pace,1.)
 duration=([*START[1:],DURATION][scene]-START[scene])
 progress=min(1,u/duration)
 if progress<.48: segment=0; blend=ease(progress/.48)
 else: segment=1; blend=ease((progress-.48)/.52)
 path={0:((1.08,250,505),(1.37,250,445),(1.53,300,610)),
       1:((1.05,230,505),(1.30,270,470),(1.43,270,545)),
       2:((1.08,270,520),(1.51,355,570),(1.70,408,675)),
       3:((1.10,270,475),(1.38,270,355),(1.48,270,395)),
       4:((1.36,366,625),(1.65,405,690),(1.38,270,455)),
       5:((1.12,270,565),(1.37,270,490),(1.55,290,650)),
       6:((1.05,270,470),(1.18,272,465),(1.28,270,545)),
       7:((1.12,270,495),(1.42,260,390),(1.30,260,520))}[scene]
 a,b=path[segment:segment+2]
 zoom=1+(lerp(a[0],b[0],blend)-1)*extent
 cx=lerp(a[1],b[1],blend)+1.8*math.sin(t*.8)
 cy=lerp(a[2],b[2],blend)+1.5*math.sin(t*.7)
 if zoom>1:
  cw=W/zoom;ch=H/zoom
  l=max(0,min(W-cw,cx-cw/2));top=max(0,min(H-ch,cy-ch/2))
  # EXTENT transform keeps subpixel camera motion instead of rounding crop edges.
  im=im.transform((W,H),Image.Transform.EXTENT,(l,top,l+cw,top+ch),Image.Resampling.BICUBIC)
 # Film grain, soft lamp bloom, vignette and short animated subtitles.
 if not hasattr(frame,'grain'):
  import random
  rng=random.Random(104)
  noise=Image.new('RGBA',(W,H),(0,0,0,0));nd=ImageDraw.Draw(noise)
  for _ in range(2400):
   x=rng.randrange(W);y=rng.randrange(H);nd.point((x,y),fill=(243,220,179,rng.randrange(5,23)))
  frame.grain=noise
 im=Image.alpha_composite(im.convert('RGBA'),frame.grain)
 im=im.convert('RGB')
 if not hasattr(frame,'vignette'):
  m=Image.new('L',(W,H),48);q=ImageDraw.Draw(m);q.ellipse((-210,-240,W+210,H+180),fill=255);frame.vignette=m.filter(ImageFilter.GaussianBlur(130))
 im=Image.composite(im,Image.new('RGB',(W,H),'#100e18'),frame.vignette);d=ImageDraw.Draw(im)
 d.rounded_rectangle((16,16,105,50),radius=9,fill='#162629',outline='#4dcaba',width=2);txt(d,(60,33),'Clip4U',15,'#e6e7d6')
 if active:
  _,who,line,cues,at,words=active
  # Word-aligned phrases have a fixed screen position; no jumping two-line block.
  ms=at*1000
  current=max(0,next((i for i,w in reversed(list(enumerate(words))) if w['startMs']<=ms),0))
  start=(current//3)*3
  phrase=' '.join(w['text'] for w in words[start:start+3])
  txt(d,(270,778),phrase,30 if len(phrase)>22 else 34,'#ffffff')
 # Brief optical dissolve at scene boundaries, while the audio remains continuous.
 if scene and u<.18:
  previous=frame(START[scene]-.22,spoken)
  im=Image.blend(previous,im,ease(u/.18))
 return im

def render(root,dest):
 root=Path(root);cache={v['id']:v for p in (root/'generated/cache').glob('*.json') if (v:=json.loads(p.read_text())).get('id') in VOICE}
 if set(cache)!=set(VOICE):raise RuntimeError('Incomplete voices or mouth cues')
 spoken=[(k,VOICE[k],cache[k]['durationMs']/1000,cache[k]['speaker'],cache[k]['text'],cache[k]['mouthCues'],cache[k]['words']) for k in VOICE]
 args=[];fil=[];mix=[]
 for i,(k,at,*_) in enumerate(spoken,1):
  args+=['-i',str(root/'voice'/f'{k}.wav')];delay=int(at*1000);fil.append(f'[{i}:a]adelay={delay}|{delay}[v{i}]');mix.append(f'[v{i}]')
 fil.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=longest:normalize=0,apad=whole_dur=40[aout]')
 cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0',*args,'-filter_complex',';'.join(fil),'-map','0:v','-map','[aout]','-vf','scale=720:1280,colorchannelmixer=rr=1.12:gg=0.90:bb=0.84','-t','40','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(dest)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  for i in range(DURATION*FPS):
   p.stdin.write(frame(i/FPS,spoken).tobytes())
   if i%(10*FPS)==0:print(i//FPS,flush=True)
  p.stdin.close();err=p.stderr.read().decode()
  if p.wait()!=0:raise RuntimeError(err[-2000:])
 finally:
  if p.poll() is None:p.kill()

if __name__=='__main__':render(sys.argv[1],sys.argv[2])
