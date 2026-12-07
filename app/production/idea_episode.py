"""Original 40-second Clip4U illustrated explainer, with timed cartoon dialogue."""
import bisect
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter

W,H,FPS,DURATION=540,960,18,40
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
 d.rectangle((0,0,W,H),fill='#203634')
 for y in range(0,673):
  k=y/673;d.line((0,y,W,y),fill=(int(22+13*k),int(35+14*k),int(36+12*k)))
 d.rectangle((0,510,W,680),fill='#20332f')
 for y in (518,582,642):d.line((0,y,W,y),fill='#3d5147',width=3)
 d.polygon([(0,673),(W,673),(W,H),(0,H)],fill='#624a3a')
 for y in range(710,H,61):d.line((0,y,W,y),fill='#7e5a40',width=3)
 d.ellipse((-75,700,615,1030),fill='#573b2d',outline='#c79861',width=18)
 d.ellipse((13,739,527,970),outline='#e6b678',width=15)
 d.line((270,0,270,108),fill='#363431',width=5)
 d.ellipse((243,100,297,170),fill='#fce3a7')
 d.ellipse((256,114,284,149),fill='#fff2cc')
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

def inventor(d,x=270,y=734,t=0,pose='sit',face='thinking',shape='X'):
 bob=int(math.sin(t*3)*2)
 d.ellipse((x-68,y-7,x+72,y+13),fill='#332b29')
 if pose=='sit':
  d.rectangle((x-70,y-135,x+70,y-116),fill='#8c6949');d.line((x-55,y-120,x-63,y+2),fill='#5c4033',width=9);d.line((x+55,y-120,x+63,y+2),fill='#5c4033',width=9)
  d.line((x-45,y-60,x-75,y+3),fill='#282632',width=15);d.line((x+42,y-60,x+70,y+3),fill='#282632',width=15)
 else:
  d.line((x-24,y-66,x-34,y+4),fill='#272632',width=14);d.line((x+20,y-66,x+39,y+4),fill='#272632',width=14)
 d.rounded_rectangle((x-48,y-239+bob,x+51,y-65+bob),radius=42,fill='#466c88',outline='#192a32',width=6)
 hy=y-297+bob
 d.ellipse((x-72,hy-68,x+72,hy+66),fill='#f0d3b4',outline='#3c2928',width=8)
 d.pieslice((x-76,hy-77,x+76,hy+28),180,355,fill='#34272a')
 for dx in (-28,28):
  if face=='sleep':d.arc((x+dx-15,hy-6,x+dx+15,hy+12),190,340,fill='#453035',width=5)
  else:
   d.ellipse((x+dx-11,hy-5,x+dx+11,hy+12),fill='#fdf8e7')
   d.ellipse((x+dx-3,hy-1,x+dx+4,hy+9),fill='#302730')
  d.line((x+dx-15,hy-18,x+dx+14,hy-22 if face=='thinking' else hy-18),fill='#3c292a',width=5)
 if shape not in ('X','A') or face=='surprised':d.ellipse((x-10,hy+29,x+10,hy+47),fill='#6b3b41')
 elif face=='thinking':d.line((x-12,hy+35,x+13,hy+35),fill='#6b3b41',width=3)
 else:d.arc((x-13,hy+28,x+13,hy+44),10,170,fill='#6b3b41',width=4)
 # Coherent arm movement: released right hand drops when sleep takes over.
 left=(x-90,y-176);right=(x+94,y-173)
 if pose=='write':left=(x-104,y-97);right=(x+100,y-110)
 if pose=='jolt':left=(x-119,y-240);right=(x+115,y-252)
 if face=='sleep':right=(x+90,y-130)
 for p in (left,right):
  d.line((x+( -40 if p==left else 40),y-180,p[0],p[1]),fill='#2b292f',width=11)
  d.ellipse((p[0]-10,p[1]-10,p[0]+10,p[1]+10),fill='#f0d3b4')
 return left,right

def frame(t,spoken):
 scene=min(7,bisect.bisect_right(START,t)-1);u=t-START[scene]
 im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
 workshop(d,t)
 active=next(((key,who,line,cues,t-at) for key,at,duration,who,line,cues in spoken if at<=t<at+duration),None)
 shape=mouth(active[3],active[4]) if active and active[1]=='inventor' else 'X'
 if scene==0:
  d.rounded_rectangle((105,688,433,728),radius=8,fill='#966b49')
  for i in range(3):
   px=118+i*99;d.rectangle((px,656,px+70,700),fill='#e7d5af');d.line((px+6,681,px+63,669),fill='#536a66',width=3)
  inventor(d,250,736,t,pose='sit',face='thinking')
  txt(d,(268,323),'ONE UNSOLVED IDEA',17,'#ebd8aa')
 elif scene==1:
  inventor(d,270,744,t,pose='sit',face='thinking')
  d.rounded_rectangle((66,666,153,684),radius=5,fill='#8a6447');d.line((87,684,80,778),fill='#6c493a',width=6)
  plate(d,115,754);plate(d,432,754)
  txt(d,(268,269),'A STRANGE NAP',19,'#f3d9a1')
 elif scene==2:
  plate(d,113,759);plate(d,427,759)
  inventor(d,270,747,t,pose='sit',face='thinking')
  ball(d,172,563);ball(d,367,563)
  if u>2:
   d.line((160,585,123,712),fill='#b2d2d4',width=4)
   txt(d,(270,345),'BALL → PAN',20,'#f6e4b7')
 elif scene==3:
  inventor(d,270,761,t,pose='sit',face='sleep')
  plate(d,427,760);ball(d,367,lerp(570,620,ease(u/5)))
  # A transparent thought cloud with only original symbolic ideas.
  for i in range(7):
   x=90+i*60;y=310+int(26*math.sin(t*3+i))
   d.ellipse((x-15,y-15,x+15,y+15),fill='#5ca8b7',outline='#d3e7c8',width=3)
   if i:d.line((x-55,y+20,x-17,y),fill='#bcd989',width=3)
  txt(d,(267,258),'BETWEEN AWAKE & ASLEEP',16,'#ecdeb4')
 elif scene==4:
  plate(d,427,760);plate(d,115,760)
  inventor(d,268,746,t,pose='jolt' if u>2 else 'sit',face='surprised' if u>2 else 'sleep')
  y=lerp(575,748,ease(u/1.9));ball(d,367,y,glow=u>1.8)
  if u>1.8:
   for r in (26,49,75):d.arc((367-r,750-r/3,367+r,750+r/3),5,175,fill='#f2d38a',width=4)
   txt(d,(371,677),'CLANG!',28,'#f6d17c')
 elif scene==5:
  d.rounded_rectangle((63,684,474,714),radius=8,fill='#8d684a')
  d.rectangle((150,630,387,692),fill='#ebdcbd',outline='#c1a37c',width=4)
  inventor(d,260,751,t,pose='write',face='surprised' if u<1 else 'thinking',shape=shape)
  if u>1:d.line((190,660,lerp(205,350,ease((u-1)/2)),660),fill='#3e7a87',width=4)
  txt(d,(270,343),'WRITE IT DOWN',19,'#f3d9aa')
 elif scene==6:
  d.rectangle((66,218,474,657),fill='#152e3d',outline='#a2baac',width=5)
  for j,(name,color) in enumerate([('AWAKE','#8db9a7'),('SLEEP ONSET','#e5bd73'),('DEEP SLEEP','#527594')]):
   y=280+j*117;d.rectangle((93,y,447,y+95),fill=color)
   txt(d,(270,y+34),name,18,'#14242d')
   if j==1:
    x=lerp(130,417,ease((u%2)/2));d.ellipse((x-12,y+57,x+12,y+81),fill='#304d5a')
  txt(d,(270,708),'A RESEARCHED CREATIVE MOMENT',16,'#f8e2bb')
 else:
  inventor(d,250,751,t,pose='write',face='thinking')
  d.ellipse((385,356,468,462),fill='#fff0ab',outline='#c69b59',width=6)
  d.line((426,455,426,487),fill='#d5ac65',width=8)
  for i in range(4):d.line((420+i*5,492,420+i*5,504),fill='#d5ac65',width=3)
  d.rectangle((102,696,374,727),fill='#eeddb7')
  txt(d,(270,300),'CATCH THE IDEA',22,'#f6dfaf')
 # Shot changes with an emotional hold around the falling ball.
 pace=os.environ.get('CLIP4U_PACE','fast')
 interval={'measured':3.2,'fast':1.8,'rapid':1.25}.get(pace,1.8)
 shot=int(u/interval)%3;zoom=(1,1.19,1.37)[shot]
 if scene in (3,4):zoom=min(zoom,1.22)
 if zoom>1:
  cw=W/zoom;ch=H/zoom;cx=270+(20 if scene in (2,4) else 0);cy=535
  l=max(0,min(W-cw,cx-cw/2));top=max(0,min(H-ch,cy-ch/2))
  im=im.crop((int(l),int(top),int(l+cw),int(top+ch))).resize((W,H),Image.Resampling.BICUBIC)
 # Rounded lighting, captions and brand on separate layer.
 if not hasattr(frame,'vignette'):
  m=Image.new('L',(W,H),80);q=ImageDraw.Draw(m);q.ellipse((-130,-190,W+130,H+160),fill=245);frame.vignette=m.filter(ImageFilter.GaussianBlur(82))
 im=Image.composite(im,Image.new('RGB',(W,H),'#100e18'),frame.vignette);d=ImageDraw.Draw(im)
 d.rounded_rectangle((16,16,112,53),radius=10,fill='#10262a',outline='#2cd3b5',width=2);txt(d,(64,35),'Clip4U',16,'#33d6b7')
 if active:
  _,who,line,_,_=active
  words=line.split();max_chars=32;lines=[];cur=''
  for word in words:
   test=(cur+' '+word).strip()
   if len(test)>max_chars:lines.append(cur);cur=word
   else:cur=test
  if cur:lines.append(cur)
  d.rounded_rectangle((18,822,522,912),radius=12,fill='#14232b',outline='#b68a5a',width=2)
  for i,s in enumerate(lines[:2]):txt(d,(270,850+i*32),s,21)
 return im

def render(root,dest):
 root=Path(root);cache={v['id']:v for p in (root/'generated/cache').glob('*.json') if (v:=json.loads(p.read_text())).get('id') in VOICE}
 if set(cache)!=set(VOICE):raise RuntimeError('Incomplete voices or mouth cues')
 spoken=[(k,VOICE[k],cache[k]['durationMs']/1000,cache[k]['speaker'],cache[k]['text'],cache[k]['mouthCues']) for k in VOICE]
 args=[];fil=[];mix=[]
 for i,(k,at,*_) in enumerate(spoken,1):
  args+=['-i',str(root/'voice'/f'{k}.wav')];delay=int(at*1000);fil.append(f'[{i}:a]adelay={delay}|{delay}[v{i}]');mix.append(f'[v{i}]')
 fil.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=longest:normalize=0,apad=whole_dur=40[aout]')
 cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0',*args,'-filter_complex',';'.join(fil),'-map','0:v','-map','[aout]','-vf','fps=24,scale=720:1280','-t','40','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(dest)]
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
