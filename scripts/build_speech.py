"""Offline, resumable Qwen English teaching-audio build; never edits the old project."""
import argparse, gc, hashlib, json, os, re, subprocess, time, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.speech-work'
PUBLIC = ROOT / 'assets' / 'speech'
DESIGN = 'mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit'
BASE = 'mlx-community/Qwen3-TTS-12Hz-1.7B-Base-4bit'
OLD = Path('/Users/cwl/Documents/ChatGPT/玩/狼人杀第二局视频/千问配音试听')
os.environ.setdefault('HF_HOME', str(WORK / 'hf-cache'))
os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
MASTER_REFERENCE = 'Hello, and welcome. Take your time and listen carefully. The weather is sunny today. Would you like a cup of tea? We can learn something new, one small step at a time.'
REFERENCE = 'Hello, and welcome. Take your time and listen carefully.'
VOICE = dict(id='teacher-en-us-female-v1', model=BASE, designModel=DESIGN,
    referenceText=REFERENCE, designReferenceText=MASTER_REFERENCE, seed=18033,
    description='A warm adult female teacher, native General American English. Clear precise consonants and naturally distinct vowels. Calm, friendly and encouraging, with a comfortable midrange voice. Speak slightly slowly with natural connected speech and short sentence pauses. No whisper, no breathiness, no exaggerated acting, no music.',
    language='English', temperature=.65, top_p=.9, repetition_penalty=1.5)
LETTER_NAMES=dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ',['ay','bee','see','dee','ee','eff','gee','aitch','eye','jay','kay','ell','em','en','oh','pee','cue','are','ess','tee','you','vee','double you','ex','why','zee']))
LETTER_NAMES.update(D='D.',N='N.',Z='Z.')
TOKEN = re.compile(r"[A-Za-z]+(?:['’‘-][A-Za-z]+)*|\d+(?::\d+)?(?:[-–]\d+)?")

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    temp.replace(path)

def key(text):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',str(text)).translate(str.maketrans({'’':"'",'‘':"'",'–':'-','—':'-'}))).strip().lower()

def clean(text):
    text=re.sub(r'^\s*Person\s*\d+\s*[:：]?\s*','',str(text),flags=re.I)
    return re.sub(r'[·（(\s]+$','',re.split(r'[\u4e00-\u9fff]',text)[0]).strip()

def number(n):
    ones=['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve','thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen']
    if n<20:return ones[n]
    if n<100:return ['','','twenty','thirty','forty','fifty','sixty','seventy','eighty','ninety'][n//10]+(' '+ones[n%10] if n%10 else '')
    if n<1000:return ones[n//100]+' hundred'+(' '+number(n%100) if n%100 else '')
    return str(n)

def spoken(text):
    s=unicodedata.normalize('NFKC',text).replace('’',"'").replace('‘',"'")
    s=re.sub(r'\b(\d{1,2}):(\d{2})\b',lambda m:number(int(m[1]))+('' if m[2]=='00' else ' '+('oh ' if int(m[2])<10 else '')+number(int(m[2]))),s)
    s=re.sub(r'\b(\d+)\s*[-–]\s*(\d+)\b',lambda m:number(int(m[1]))+' to '+number(int(m[2])),s)
    ords={'1':'first','2':'second','3':'third','4':'fourth','5':'fifth','6':'sixth','7':'seventh','8':'eighth','9':'ninth','10':'tenth','11':'eleventh','12':'twelfth'}
    s=re.sub(r'\b(\d+)(?:st|nd|rd|th)\b',lambda m:ords.get(m[1],m[0]),s,flags=re.I)
    s=re.sub(r'\b\d+\b',lambda m:number(int(m[0])) if len(m[0])<4 else m[0],s)
    return re.sub(r'\b([ap])\s*\.\s*m\s*\.',lambda m:m[1].upper()+' M',s,flags=re.I)

def fingerprint(item,reference_sha):
    # Occurrences/Chinese/source pages do not change the sound being generated.
    signature=dict(spokenText=item['spokenText'],readingKind='letter' if item['kind']=='letter' else 'english',voice=VOICE,reference=reference_sha)
    return hashlib.sha256(json.dumps(signature,sort_keys=True).encode()).hexdigest()

def corpus():
    previous=json.loads((WORK/'corpus.json').read_text()) if (WORK/'corpus.json').exists() else {}
    previous_entries={x.get('key',key(x['text'])):x for x in previous.get('entries',[])}
    canonical_path=WORK/'reading-canonical.json'
    canonical=json.loads(canonical_path.read_text()) if canonical_path.exists() else previous_entries
    entries={}; by_course={}; sound_keys=[]
    def add(text, source, kind='phrase',speech_key=None,spoken_override=None):
        if not text or not TOKEN.search(text): return
        k=speech_key or key(text); ident=hashlib.sha256(k.encode()).hexdigest()[:24]
        if k not in entries:
            reading=spoken_override or spoken(text)
            prior=canonical.get(k) or previous_entries.get(k)
            # A new heading such as "Use" must not replace an already reviewed
            # "use" clip. Explicit context/letter keys still distinguish readings.
            if prior and key(prior['spokenText'])==key(reading) and (prior['kind']=='letter')==(kind=='letter'):
                reading=prior['spokenText']
            entries[k]=dict(id=ident,key=k,text=text,spokenText=reading,kind=kind,sources=[])
        if source not in entries[k]['sources']:entries[k]['sources'].append(source)
        return k
    manifest=json.loads((ROOT/'courses/manifest.json').read_text())
    sound=json.loads((ROOT/'js/data.js').read_text().split('const SOUND_GROUPS = ',1)[1].strip().rstrip(';'))
    # Minimal pairs first, then course sentences; words last. Every runtime reading path is covered.
    for gi,g in enumerate(sound):
        for pi,p in enumerate(g['pairs']):
            for side in ['a','b']:
                k=add(p[side],f'sound:{gi}:{pi}:{side}','sound')
                sound_keys.append(k)
    add('Hello! Nice to meet you.','settings:voice-preview')
    for m in manifest['courses']:
        c=json.loads((ROOT/m['data']).read_text()); course_keys=[]
        for i,item in enumerate(c['items']):
            course_keys.append(add(item.get('readEn',item['en']),f'{m["id"]}:item:{i}',kind='letter' if item.get('kind')=='letter' else 'phrase',speech_key=item.get('speechKey'),spoken_override=LETTER_NAMES.get(item.get('readEn','')) if item.get('kind')=='letter' else None))
        for slide in c['slides']:
            for li,line in enumerate([slide.get('head'),*slide.get('lines',[])]):
                if line:
                    course_keys.append(add(clean(line.get('readEn',line.get('en',''))),f'{m["id"]}:page:{slide["page"]}:{li}',kind='letter' if line.get('kind')=='letter' else 'phrase',speech_key=line.get('speechKey'),spoken_override=LETTER_NAMES.get(line.get('readEn','')) if line.get('kind')=='letter' else None))
        by_course[m['id']]=set(filter(None,course_keys))
    for m in manifest['courses']:
        c=json.loads((ROOT/m['data']).read_text())
        for i,item in enumerate(c['items']):
            if item.get('kind')=='letter':continue
            for w in TOKEN.findall(item.get('readEn',item['en'])):
                override=c.get('wordOverrides',{}).get(w.lower(),{})
                by_course[m['id']].add(add(w,f'{m["id"]}:word:{i}','word',override.get('speechKey'),override.get('spokenText')))
    all_entries=list(entries.values())
    # One-time migration: verify legacy identity and actual MP3 bytes before keeping it.
    if previous and (WORK/'teacher-reference.wav').exists():
        refhash=hashlib.sha256((WORK/'teacher-reference.wav').read_bytes()).hexdigest()
        old={x['id']:x for x in previous.get('entries',[])};migrated=0
        for item in all_entries:
            prior=old.get(item['id']);stamp=WORK/'stamps'/f'{item["id"]}.json';clip=PUBLIC/'clips'/f'{item["id"]}.mp3'
            if not prior or prior['spokenText']!=item['spokenText'] or not stamp.exists() or not clip.exists():continue
            record=json.loads(stamp.read_text());legacy=hashlib.sha256(json.dumps(dict(item=prior,voice=VOICE,reference=refhash),sort_keys=True).encode()).hexdigest()
            if record['fingerprint']==legacy and record['sha256']==hashlib.sha256(clip.read_bytes()).hexdigest():
                record['legacyFingerprint']=record['fingerprint'];record['fingerprint']=fingerprint(item,refhash);record['cacheVersion']=2;save(stamp,record);migrated+=1
        if migrated:print('Verified legacy audio retained: '+str(migrated),flush=True)
    save(WORK/'corpus.json',dict(voice=VOICE,entries=all_entries,courses={k:sorted(v) for k,v in by_course.items()},soundKeys=sorted(set(sound_keys))))
    print(json.dumps({'entries':len(all_entries),'courses':len(by_course),'soundWords':len(set(sound_keys))}),flush=True)
    return all_entries

def local_model(repo):
    registry=WORK/'local-models.json'
    if registry.exists():
        mapping=json.loads(registry.read_text())
        if repo in mapping and Path(mapping[repo]).is_dir():return mapping[repo]
    return repo

def ffmpeg():
    import shutil
    return os.environ.get('SPEECH_FFMPEG') or shutil.which('ffmpeg') or '/Applications/Downie 4.app/Contents/Resources/ffmpeg'

def package_entry(item, audio, sr, fingerprint, seconds):
    import numpy as np, soundfile as sf
    a=np.asarray(audio).reshape(-1)
    if not np.isfinite(a).all() or len(a)<sr*.13 or np.max(np.abs(a))<.005:raise RuntimeError('Invalid generated audio: '+item['id'])
    # Leave breaths and short pauses, but remove excessive leading/trailing silence.
    active=np.where(np.abs(a)>.004)[0]
    a=a[max(0,active[0]-int(sr*.07)):min(len(a),active[-1]+int(sr*.12))]
    raw=WORK/'raw'/f'{item["id"]}.wav'; raw.parent.mkdir(parents=True,exist_ok=True)
    sf.write(raw,a,sr,subtype='PCM_16')
    out=PUBLIC/'clips'/f'{item["id"]}.mp3';out.parent.mkdir(parents=True,exist_ok=True)
    tmp=out.with_suffix('.tmp.mp3')
    subprocess.run([ffmpeg(),'-nostdin','-v','error','-y','-i',str(raw),'-af','loudnorm=I=-18:TP=-2:LRA=9','-ar','24000','-ac','1','-c:a','libmp3lame','-b:a','64k',str(tmp)],check=True)
    tmp.replace(out)
    stamp=dict(id=item['id'],fingerprint=fingerprint,duration=round(len(a)/sr,3),generationSeconds=round(seconds,2),bytes=out.stat().st_size,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),model=BASE,voiceId=VOICE['id'])
    save(WORK/'stamps'/f'{item["id"]}.json',stamp)
    return stamp

def indexes():
    data=json.loads((WORK/'corpus.json').read_text()); entries={x.get('key',key(x['text'])):x for x in data['entries']}
    reference_sha=hashlib.sha256((WORK/'teacher-reference.wav').read_bytes()).hexdigest() if (WORK/'teacher-reference.wav').exists() else None
    verified={}
    for k,item in entries.items():
        clip=PUBLIC/'clips'/f'{item["id"]}.mp3';stamp=WORK/'stamps'/f'{item["id"]}.json'
        if not reference_sha or not clip.exists() or not stamp.exists():continue
        record=json.loads(stamp.read_text())
        if record['fingerprint']==fingerprint(item,reference_sha) and record['sha256']==hashlib.sha256(clip.read_bytes()).hexdigest():verified[k]=record
    def index(keys):
        clips={}
        for k in keys:
            item=entries[k]; out=PUBLIC/'clips'/f'{item["id"]}.mp3';stamp=WORK/'stamps'/f'{item["id"]}.json'
            if k in verified:
                s=verified[k];clips[k]=dict(src=str(out.relative_to(ROOT)),text=item['text'],spokenText=item['spokenText'],duration=s['duration'],sha256=s['sha256'],reviewStatus=s.get('reviewStatus','machine-checked'),reviewNote=s.get('reviewNote',''))
        return dict(version=1,voiceId=VOICE['id'],label='千问 · 美式英语女教师',clips=clips)
    for course,keys in data['courses'].items():save(PUBLIC/'indexes'/f'{course}.json',index(keys))
    shared=set(data['soundKeys']);shared.add(key('Hello! Nice to meet you.'))
    # Time abbreviations can use letter-name clips from any course.
    shared.update(k for k in entries if k.startswith('letter-name:'))
    save(PUBLIC/'indexes/shared.json',index(shared))
    finished=len(verified)
    save(PUBLIC/'manifest.json',dict(version=1,voiceId=VOICE['id'],label='千问 · 美式英语女教师',language='en-US',model=BASE,total=len(entries),ready=finished,complete=finished==len(entries),baseRate=1,courses={k:f'assets/speech/indexes/{k}.json' for k in data['courses']},shared='assets/speech/indexes/shared.json',qualityStatus='机器检查与重点复核记录见本机验证文档；不代表真人教师认证'))
    save(PUBLIC/'generation-inventory.json',dict(voice=VOICE,items=[dict(**x,generated=(PUBLIC/'clips'/f'{x["id"]}.mp3').exists(),audio=json.loads((WORK/'stamps'/f'{x["id"]}.json').read_text()) if (WORK/'stamps'/f'{x["id"]}.json').exists() else None) for x in data['entries']]))
    return finished,len(entries)

def generate(limit=0,batch_size=4,phrases_only=False):
    import mlx.core as mx
    import mlx.nn as nn
    import numpy as np, soundfile as sf
    from mlx_audio.tts.utils import load_model
    corpus(); reference=WORK/'teacher-reference.wav'; profile=WORK/'teacher-profile.json'; master=WORK/'teacher-design-master.wav'
    if reference.exists() and profile.exists() and not master.exists() and json.loads(profile.read_text()).get('referenceText')==MASTER_REFERENCE:
        import shutil
        shutil.copyfile(reference,master)
    profile_hash=hashlib.sha256(json.dumps(VOICE,sort_keys=True).encode()).hexdigest()
    if not reference.exists() or not profile.exists() or json.loads(profile.read_text()).get('fingerprint')!=profile_hash:
        started=time.monotonic()
        if not master.exists():
            model=load_model(local_model(DESIGN)); mx.random.seed(VOICE['seed']);chunks=[]
            for result in model.generate(text=MASTER_REFERENCE,instruct=VOICE['description'],lang_code='English',temperature=.65,top_p=.9,repetition_penalty=1.15,max_tokens=900,verbose=False):
                mx.eval(result.audio);chunks.append(np.asarray(result.audio).reshape(-1))
            sf.write(master,np.concatenate(chunks),model.sample_rate,subtype='PCM_16')
            del model,chunks,result;gc.collect();mx.clear_cache()
        signal,sr=sf.read(master);step=sr//100;blocks=signal[:len(signal)//step*step].reshape(-1,step)
        silent=np.sqrt(np.mean(blocks*blocks,axis=1))<.005;start=None;cut=None
        for i,state in enumerate(silent):
            if state and start is None:start=i
            if not state and start is not None:
                if 3<=start*.01<=4.8 and i-start>=20:cut=int((start+i)/2*.01*sr);break
                start=None
        if cut is None:raise RuntimeError('Cannot locate the full second-sentence pause; do not guess the reference transcript')
        sf.write(reference,signal[:cut],sr,subtype='PCM_16')
        save(profile,dict(**VOICE,fingerprint=profile_hash,referenceSeconds=cut/sr,generationSeconds=time.monotonic()-started,source='First two complete sentences of the same designed teacher voice; trimmed at silence.'))
        print('English teacher reference created',flush=True)
    voice_sha=hashlib.sha256(reference.read_bytes()).hexdigest()
    data=json.loads((WORK/'corpus.json').read_text());pending=[]
    for item in data['entries']:
        if phrases_only and item['kind']=='word':continue
        item_fingerprint=fingerprint(item,voice_sha)
        stamp=WORK/'stamps'/f'{item["id"]}.json'
        if not (PUBLIC/'clips'/f'{item["id"]}.mp3').exists() or not stamp.exists() or json.loads(stamp.read_text()).get('fingerprint')!=item_fingerprint:pending.append((item,item_fingerprint))
    if limit:pending=pending[:limit]
    if not pending:print(indexes(),flush=True);return
    model=load_model(local_model(BASE))
    # This Mac has 8 GB RAM. Cache the one immutable teacher reference and release
    # its encoders, keeping the actual speech-generation/decoder weights intact.
    reference_signal,reference_sr=sf.read(reference,dtype='float32')
    if reference_sr!=model.sample_rate:raise RuntimeError('Reference sample rate changed')
    ref_array=mx.array(reference_signal)
    fixed_speaker=model.extract_speaker_embedding(ref_array);mx.eval(fixed_speaker)
    object.__setattr__(model,'extract_speaker_embedding',lambda audio:fixed_speaker)
    model.speaker_encoder=nn.Identity()
    _primed=model._prepare_icl_generation_inputs(text='Hello.',ref_audio=ref_array,ref_text=REFERENCE,language='English')
    mx.eval(*_primed);del _primed
    if len(model._icl_cache)!=1:raise RuntimeError('Teacher reference was not cached')
    class CachedReferenceOnly(nn.Module):
        def encode(self,audio):raise RuntimeError('Reference changed after caching; reload the model')
    model.speech_tokenizer.encoder_model=CachedReferenceOnly()
    gc.collect();mx.clear_cache()
    print('Immutable reference cached; encoder weights released. Active GB: '+str(round(mx.get_active_memory()/1024**3,2)),flush=True)
    for begin in range(0,len(pending),batch_size):
        batch=pending[begin:begin+batch_size]; tick=time.monotonic(); mx.random.seed(VOICE['seed']+begin)
        print(f'Start batch {begin+1}-{begin+len(batch)}/{len(pending)}: '+repr([x[0]['text'] for x in batch]),flush=True)
        results={}
        if batch_size==1:
            parts=[]
            for result in model.generate(text=batch[0][0]['spokenText'],ref_audio=ref_array,ref_text=REFERENCE,lang_code='English',temperature=.65,top_p=.9,repetition_penalty=1.5,max_tokens=1400,verbose=False):
                mx.eval(result.audio);parts.append(np.asarray(result.audio).reshape(-1))
            results[0]=np.concatenate(parts)
        else:
            for result in model.batch_generate(texts=[x[0]['spokenText'] for x in batch],ref_audio=ref_array,ref_text=REFERENCE,lang_code='English',temperature=.65,top_p=.9,repetition_penalty=1.5,max_tokens=1400,verbose=False):
                mx.eval(result.audio);results[result.sequence_idx]=np.asarray(result.audio).reshape(-1)
        for i,(item,item_fingerprint) in enumerate(batch):
            if i not in results:raise RuntimeError('Batch missing output: '+item['id'])
            stamp=package_entry(item,results[i],model.sample_rate,item_fingerprint,(time.monotonic()-tick)/len(batch))
            print('DONE '+json.dumps(dict(text=item['text'],**stamp),ensure_ascii=False),flush=True)
        del results,result;gc.collect();mx.clear_cache()
        done,total=indexes();print(f'PROGRESS {done}/{total}',flush=True)
    del model;gc.collect();mx.clear_cache()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','generate','indexes']);parser.add_argument('--limit',type=int,default=0);parser.add_argument('--batch-size',type=int,default=4);parser.add_argument('--phrases-only',action='store_true');args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if args.stage=='prepare':corpus();indexes()
    elif args.stage=='indexes':print(indexes())
    else:generate(args.limit,args.batch_size,args.phrases_only)
