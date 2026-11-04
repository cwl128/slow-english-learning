"""Independent source/asset regression audit for the nine beginner course snapshots."""
import hashlib,json,re,sys
from pathlib import Path
from pptx import Presentation
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def walk(shapes):
 for s in shapes:
  if s.shape_type==6:yield from walk(s.shapes)
  else:yield s
manifest=json.loads((ROOT/'courses/manifest.json').read_text());courses=manifest['courses']
beg=[c for c in courses if c.get('level')=='beginner'];old=[c for c in courses if c.get('level')!='beginner']
assert len(beg)==9 and len(old)==8
assert len({c['id'] for c in courses})==17
baseline=json.loads((ROOT/'.course-work/before-beginner.json').read_text());unchanged_courses=unchanged_audio=0
for name,digest in baseline.items():
 if name.startswith('assets/speech/clips/') or (name.startswith('courses/') and name not in ['courses/manifest.json']):
  assert sha(ROOT/name)==digest,('regression',name)
  if name.startswith('assets/'):unchanged_audio+=1
  else:unchanged_courses+=1
records=[]
for course in courses:
 data=json.loads((ROOT/course['data']).read_text());download=ROOT/course['download']
 assert sha(download)==course['sourceSha256'] and download.stat().st_size==course['downloadBytes']
 assert data['id']==course['id'] and len(data['slides'])==course['pageCount'] and len(data['items'])==course['itemCount']
 for index,slide in enumerate(data['slides'],1):assert slide['page']==index
 if course in beg:
  source=Presentation(download);assert len(source.slides)==len(data['slides'])
  for source_slide,slide in zip(source.slides,data['slides']):
   texts=[s.text for s in walk(source_slide.shapes) if s.has_text_frame and s.text.strip()]
   assert texts==slide['sourceTexts'],('text-shape coverage',course['id'],slide['page'])
   assert any(x.get('sourcePagePreview') for x in slide['images'])
   for image in slide['images']:
    with Image.open(ROOT/image['src']) as im:im.verify()
  pages=[x['sourcePage'] for x in data['items']]
  if course['number']!=2:assert pages==sorted(pages)
  for item in data['items']:
   assert item['en'] and item['zh'] and 1<=item['sourcePage']<=len(data['slides'])
   assert not re.search('[\u4e00-\u9fffÀ-ɏ]',item.get('readEn',item['en'])),('non-English speech',item)
   if item.get('kind')=='letter':assert item['speechKey'].startswith('letter-name:') and item['assessmentSupported'] is False
  records.append(dict(id=course['id'],pages=len(data['slides']),items=len(data['items']),letters=sum(x.get('kind')=='letter' for x in data['items']),downloadBytes=download.stat().st_size,previewMethod=data['previewMethod']))
assert sum(x['pages'] for x in records)==241
assert sum(c['pageCount'] for c in old)==281 and sum(c['itemCount'] for c in old)==272
letters=json.loads((ROOT/'courses/b26f-letters1.json').read_text())['items']
assert [x['readEn'] for x in letters if x.get('kind')=='letter']==list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
greetings=json.loads((ROOT/'courses/b26f-greetings2.json').read_text())
assert greetings['items']==json.loads((ROOT/'courses/greet1.json').read_text())['items']
assert greetings['id']!='greet1'
report=dict(courses=records,pages=241,items=sum(x['items'] for x in records),originalCourseFilesUnchanged=unchanged_courses,originalAudioFilesUnchanged=unchanged_audio,allSeventeenDownloadsVerified=True,allBeginnerPageImagesDecoded=True,allSourceTextShapesPreserved=True)
(ROOT/'.course-work/beginner-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
