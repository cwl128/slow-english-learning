"""Local transcription QA only; never evaluates a learner or certifies phonemes."""
import os,json,sys,re,gc
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.environ['HF_HUB_OFFLINE']='1';os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
import mlx.core as mx
from mlx_audio.stt.utils import load_model
model=load_model(json.loads((ROOT/'.speech-work/local-models.json').read_text())['mlx-community/Qwen3-ASR-0.6B-8bit'])
corpus=json.loads((ROOT/'.speech-work/corpus.json').read_text());selected={}
for x in corpus['entries']:
 if x['kind']=='letter' or any(s.startswith('b26f-numbers4:item:') for s in x['sources']) and x['kind']!='word':selected[x['id']]=x
for cid in corpus['courses']:
 if not cid.startswith('b26f-'):continue
 matches=[x for x in corpus['entries'] if x['kind']!='word' and any(s.startswith(cid+':item:') for s in x['sources'])]
 x=max(matches,key=lambda i:len(i['spokenText']));selected[x['id']]=x
out=ROOT/'.speech-work/beginner-asr-audit.json';previous=json.loads(out.read_text()) if out.exists() else {};rows=previous.get('items',[])
ready={x['id']:x for x in rows};normalize=lambda s:re.sub('[^a-z0-9]','',s.lower())
for i,item in enumerate(selected.values()):
 clip=ROOT/'assets/speech/clips'/f'{item["id"]}.mp3';import hashlib
 digest=hashlib.sha256(clip.read_bytes()).hexdigest()
 if item['id'] in ready and ready[item['id']].get('sha256')==digest:continue
 result=model.generate(audio=str(clip),language='English',max_tokens=256,verbose=False)
 acceptable={normalize(item['spokenText']),normalize(item['text'])}
 row=dict(id=item['id'],text=item['text'],spokenText=item['spokenText'],heard=result.text,kind=item['kind'],exactNormalized=normalize(result.text) in acceptable,sha256=digest)
 ready[item['id']]=row
 out.write_text(json.dumps(dict(limitation='Automatic transcription hints only. Not a phoneme judgement or human teacher certification.',items=list(ready.values())),ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(dict(index=i+1,total=len(selected),**row),ensure_ascii=False),flush=True);gc.collect();mx.clear_cache()
