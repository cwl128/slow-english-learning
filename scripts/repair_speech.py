"""Context-controlled homographs/flagged words, then crop at forced-aligned boundaries.
This is synthesis QA, never a learner pronunciation assessment.
"""
import gc,hashlib,json,os,time
from pathlib import Path
from build_speech import ROOT,WORK,VOICE,BASE,REFERENCE,save,package_entry,indexes
RECIPES={
 'sad':('I feel sad today. Sad.','sad','/sæd/'),
 'cup':('This cup is for tea. Cup.','cup','/kʌp/'),
 'bat':('A bat flies at night. Bat.','bat','/bæt/'),
 'live':('I live in a small town. Live.','live','/lɪv/'),
 'close':('My home is close to school. Close.','close','/kloʊs/'),
 'wind':('The wind is blowing today. Wind.','wind','/wɪnd/'),
 'use':('We use a map. Use.','use','/juːz/'),
}
def main():
 import numpy as np,soundfile as sf,mlx.core as mx,mlx.nn as nn
 from mlx_audio.tts.utils import load_model
 corpus=json.loads((WORK/'corpus.json').read_text());items={x['text'].lower():x for x in corpus['entries']}
 todo=[]
 for k,(context,target,ipa) in RECIPES.items():
  item=items[k];stamp=json.loads((WORK/'stamps'/f'{item["id"]}.json').read_text());recipe=dict(context=context,target=target,intendedIPA=ipa,method='same-teacher-context-final-word-v2')
  if not all(stamp.get('repairRecipe',{}).get(k)==v for k,v in recipe.items()):todo.append((item,stamp,recipe))
 if not todo:print('Context repairs cached.');return
 model=load_model(BASE);signal,sr=sf.read(WORK/'teacher-reference.wav',dtype='float32');ref=mx.array(signal)
 fixed=model.extract_speaker_embedding(ref);mx.eval(fixed);object.__setattr__(model,'extract_speaker_embedding',lambda _:fixed);model.speaker_encoder=nn.Identity()
 primed=model._prepare_icl_generation_inputs(text='Hello.',ref_audio=ref,ref_text=REFERENCE,language='English');mx.eval(*primed);del primed
 class ReferenceCached(nn.Module):
  def encode(self,audio):raise RuntimeError('Reference changed')
 model.speech_tokenizer.encoder_model=ReferenceCached();gc.collect();mx.clear_cache()
 contexts=WORK/'repair-contexts';contexts.mkdir(exist_ok=True)
 for i,(item,stamp,recipe) in enumerate(todo):
  path=contexts/(item['id']+'-'+hashlib.sha256(recipe['context'].encode()).hexdigest()[:8]+'.wav')
  if path.exists():continue
  mx.random.seed(VOICE['seed']+700+i);parts=[]
  for result in model.generate(text=recipe['context'],ref_audio=ref,ref_text=REFERENCE,lang_code='English',temperature=.65,top_p=.9,repetition_penalty=1.5,max_tokens=400,verbose=False):mx.eval(result.audio);parts.append(np.asarray(result.audio).reshape(-1))
  sf.write(path,np.concatenate(parts),sr,subtype='PCM_16');print('CONTEXT '+recipe['context'],flush=True)
 del model,result,parts,ref,fixed;gc.collect();mx.clear_cache()
 from mlx_audio.stt.utils import load_model as load_aligner
 aligner=load_aligner(str(next((WORK/'model-cache/models--mlx-community--Qwen3-ForcedAligner-0.6B-8bit/snapshots').iterdir())))
 for item,stamp,recipe in todo:
  path=contexts/(item['id']+'-'+hashlib.sha256(recipe['context'].encode()).hexdigest()[:8]+'.wav');alignment=aligner.generate(audio=str(path),text=recipe['context'],language='English')
  matches=[x for x in alignment if x.text.strip('.,!?').lower()==recipe['target']]
  if not matches:raise RuntimeError('No word boundary '+str(alignment))
  word=matches[-1];signal,sr=sf.read(path,dtype='float32');start=max(0,round((word.start_time-.04)*sr));end=len(signal)
  if end-start<sr*.13:raise RuntimeError('Invalid word crop')
  out=package_entry(item,signal[start:end],sr,stamp['fingerprint'],0)
  out['repairRecipe']=recipe;out['repairRecipe']['contextSha256']=hashlib.sha256(path.read_bytes()).hexdigest();out['alignedStart']=word.start_time;out['alignedEnd']=word.end_time
  save(WORK/'stamps'/f'{item["id"]}.json',out);print('REPAIRED '+json.dumps(dict(text=item['text'],**out),ensure_ascii=False),flush=True)
 indexes()
if __name__=='__main__':main()
