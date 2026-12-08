"""CPU narrated storyboard production. No paid model calls or silent TTS fallback."""
import asyncio
import json
import re
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont

ASSETS = Path(__file__).parent / 'narrated_assets'
TOPICS = {
 'apple': {'title':'Bakit nangingitim ang mansanas?', 'aliases':['mansanas','apple','lemon'], 'lines':[
 'Bakit nangingitim ang mansanas kapag hiniwa? May simpleng paliwanag diyan!',
 'Kapag hiniwa, nasisira ang ilang selula ng mansanas. Nakikihalo ang oxygen sa hangin sa mga sangkap nito. Sa tulong ng enzyme, nabubuo ang kulay kayumanggi.',
 'Puwedeng pabagalin ng lemon juice ang prosesong ito. Nakakatulong ang asim nito para bumagal ang gawain ng enzyme.',
 'Subukan sa dalawang hiwa mula sa iisang mansanas. Lagyan ng lemon ang isa, at walang ilalagay sa kabila. Maghintay ng labinlimang minuto at ikumpara. Ano ang napansin mo?'],
 'sources':['https://www.acs.org/education/celebrating-chemistry-editions/2021-ncw/slowing-apple-browning.html']},
 'honesty': {'title':'Ang sobrang sukli', 'aliases':['katapatan','honesty','sukli','honest'], 'lines':[
 'Sa palengke, napansin ni Nico na sobra ang sukling ibinigay sa kanya. Sandali siyang napahinto. Ibabalik ba niya, o itatago na lang?',
 'Wala namang nakatingin. Pero naisip niya ang tindera, na buong umagang nag-aayos at nagtitinda. Maliit sa iba, pero mahalaga ang perang iyon.',
 'Bumalik si Nico. Ate, sobra po ang sukli ninyo. Napangiti ang tindera at nagpasalamat. Hindi na kinailangan ni Nico ng kapalit.',
 'Umuwi siyang magaan ang loob. Ang katapatan ay pagpili ng tama kahit walang pumapalakpak. Ikaw, ano ang gagawin mo kapag nasobrahan ang sukli?'], 'sources':[]},
 'help': {'title':'Ang bayong sa palengke', 'aliases':['pagtutulungan','tulong','kindness','help','bayanihan'], 'lines':[
 'Pauwi na si Nico nang makita niya ang isang matandang nahulog ang mga dalang gulay. Nagmamadali ang lahat. Hihinto kaya siya?',
 'Lumapit si Nico at nagtanong. Maaari po ba akong tumulong? Nang pumayag ang matanda, isa-isa niyang pinulot ang mga gulay at inilagay sa bayong.',
 'Nakita iyon ng tindera. Nagbigay siya ng matibay na supot. Sumunod ang isa pang mamimili at inalalayan ang matanda sa tabi ng daan.',
 'Isang maliit na tulong ang nag-anyaya sa iba na makiisa. Hindi kailangang malaki ang ambag para may magbago. Sino ang maaari mong tulungan ngayon?'], 'sources':[]},
 'practice': {'title':'Ang unang pagguhit ni Nico', 'aliases':['pagtitiyaga','practice','perseverance','drawing','guhit'], 'lines':[
 'Gustong gumuhit ni Nico ng magandang karatula para sa tindahan. Pero sa unang subok, tabingi ang mga letra. Dapat na ba siyang sumuko?',
 'Tiningnan niya kung ano ang puwedeng ayusin. Gumuhit muna siya ng gabay na linya, saka nagsanay ng isang letra. Hindi niya kailangang tapusin agad ang lahat.',
 'Sa susunod na papel, mas malinaw na ang sulat. May mali pa rin, pero alam na niya kung alin ang babaguhin. Humingi rin siya ng payo sa tindera.',
 'Ang pag-unlad ay hindi laging biglaan. Subukan, pansinin ang pagkakamali, at baguhin ang paraan. Anong maliit na bagay ang gusto mong pagpraktisan ngayon?'], 'sources':[]}
}

def plan(topic, script=''):
    if script.strip():
        lines=[x.strip() for x in script.split('\n') if x.strip()]
        if len(lines)!=4 or any(len(x)>650 for x in lines):
            raise ValueError('Use four short paragraphs, one per scene (maximum 650 characters each).')
        return {'key':'custom','title':topic,'lines':lines,'sources':[], 'custom':True}
    words=set(re.findall(r'\w+',topic.casefold()))
    matches=[(key,value) for key,value in TOPICS.items() if words.intersection(value['aliases']) or topic.casefold()==value['title'].casefold()]
    if len(matches)!=1:
        raise ValueError('Choose one supported topic: mansanas, katapatan, pagtutulungan, or pagtitiyaga. Other topics need four narration paragraphs; automatic open-ended writing is not connected.')
    key,value=matches[0]
    return dict(value,key=key,custom=False)

def run(args):
    try:return subprocess.run(args,check=True,capture_output=True,timeout=240).stdout
    except subprocess.CalledProcessError as exc:raise RuntimeError('Video processing failed: '+exc.stderr.decode(errors='replace')[-400:]) from exc

def scene_art(root,key,i):
    if key=='apple':
        x,y,w,h=[(12,62,494,710),(518,62,496,710),(12,788,494,730),(518,788,496,730)][i]
        im=Image.open(ASSETS/'apple.png').crop((x,y,x+w,y+h))
        im=ImageOps.contain(im,(720,1040))
        canvas=Image.new('RGB',(720,1280),'#fff2d4');canvas.paste(im,((720-im.width)//2,80+(1040-im.height)//2))
    else:
        canvas=ImageOps.fit(Image.open(ASSETS/'market.png').convert('RGB'),(720,1280))
        sheet=Image.open(ASSETS/'character.png').convert('RGBA')
        # Original reusable illustrated host. These are poses, not full animation.
        head=sheet.crop((77,84,589,584)).resize((260,254))
        body=sheet.crop((787,54,1096,624)).resize((171,315))
        arm=sheet.crop((671,780,1204,1097)).resize((213,127))
        host=Image.new('RGBA',(520,650))
        host.alpha_composite(body,(190,260));host.alpha_composite(head,(145,40))
        host.alpha_composite(arm.rotate([0,-12,8,0][i],resample=Image.Resampling.BICUBIC,expand=True),(260,285))
        host=host.resize((520,650) if i%2==0 else (600,750))
        canvas.paste(host,((720-host.width)//2,400 if i%2==0 else 320),host)
    d=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',25)
    d.rounded_rectangle((20,20,700,70),radius=16,fill='#fff2d4')
    d.text((360,44),'Clip4U | Araw-araw na Kaalaman',font=font,fill='#30241d',anchor='mm')
    d.rectangle((0,1120,720,1280),fill='#fff2d4')
    d.text((360,1150),'NARRATED STORYBOARD',font=font,fill='#604c3f',anchor='mm')
    d.text((360,1190),f'Scene {i+1} / 4',font=font,fill='#604c3f',anchor='mm')
    target=root/f'art{i}.png';canvas.save(target);return target

async def voice(text,path):
    import edge_tts
    await asyncio.wait_for(edge_tts.Communicate(text,'fil-PH-AngeloNeural',rate='+3%').save(str(path)),timeout=90)

def render(spec,root,target,progress=lambda x:None):
    root=Path(root);root.mkdir(parents=True,exist_ok=True);target=Path(target)
    durations=[]
    for i,line in enumerate(spec['lines']):
        progress(f'Narration {i+1}/4')
        audio=root/f'voice{i}.mp3'
        if spec['key']=='apple':shutil.copyfile(ASSETS/f'voice{i+1}.mp3',audio)
        else:
            try:asyncio.run(voice(line,audio))
            except Exception as exc:raise RuntimeError('Narration service unavailable. Retry later; no silent video was substituted.') from exc
        dur=float(run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(audio)]))+0.65
        if not 1<dur<65:raise RuntimeError('Narration length outside supported range.')
        durations.append(dur);art=scene_art(root,spec['key'],i)
        progress(f'Rendering scene {i+1}/4')
        vf=f"zoompan=z='1+0.012*on/{int(dur*30)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=720x1280:fps=30,fade=t=in:st=0:d=0.15,fade=t=out:st={dur-.15}:d=0.15"
        run(['ffmpeg','-v','error','-y','-loop','1','-i',str(art),'-i',str(audio),'-vf',vf,'-af','apad','-t',str(dur),'-r','30','-c:v','libx264','-threads','2','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-ar','44100',str(root/f'scene{i}.mp4')])
    progress('Assembling and checking narrated MP4')
    listing=root/'concat.txt';listing.write_text(''.join(f"file 'scene{i}.mp4'\n" for i in range(4)))
    temp=root/'complete.mp4'
    run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(temp)])
    metadata=json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(temp)]))
    assert any(s.get('width')==720 and s.get('height')==1280 and s.get('r_frame_rate')=='30/1' for s in metadata['streams'])
    assert any(s['codec_type']=='audio' for s in metadata['streams'])
    target.parent.mkdir(parents=True,exist_ok=True);temp.replace(target)
    return {'mode':'narrated_storyboard','research':'\n'.join(spec['sources']) or 'Original fictional teaching story; review the lesson before sharing.', 'script':'\n\n'.join(spec['lines']), 'edit_plan':'Four illustrated scenes, Tagalog narration, 9:16, 30 fps. Reusable artwork; not full character animation.', 'distribution':spec['title']+' | Clip4U', 'review_checklist':['Listen to narration','Check story and facts','Review illustrations'], 'duration_seconds':round(sum(durations),2),'topic_key':spec['key'],'custom_script':spec['custom']}
