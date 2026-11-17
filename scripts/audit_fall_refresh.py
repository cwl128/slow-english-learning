"""Source/asset regression checks for the November course refresh (not cloud assessment)."""
from pathlib import Path
from pptx import Presentation
from PIL import Image
import ast,hashlib,json,re
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT/'.course-work/update-20261115';BASE=WORK/'baseline'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def walk(shapes):
 for s in shapes:
  if s.shape_type==6:yield from walk(s.shapes)
  else:yield s
m=json.loads((ROOT/'courses/manifest.json').read_text());old=json.loads((BASE/'courses/manifest.json').read_text());new_ids=m['fallRefresh']['newCourses'];updated=m['fallRefresh']['updatedCourses']
module=ast.parse((ROOT/'scripts/import_fall_refresh.py').read_text());specs=ast.literal_eval(next(n.value for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SPECS' for t in n.targets)))
source_by_id={s[0]:s[5] for s in specs};source_by_id['b26f-routine9']='google-1J17G3V5Gva11qJJGZvLwfdZq19cbXMdq'
seen=set();images=set();pages=items=0;rows=[]
for c in m['courses']:
 assert c['id'] not in seen;seen.add(c['id'])
 data=json.loads((ROOT/c['data']).read_text());assert data['id']==c['id'];assert len(data['slides'])==c['pageCount'];assert len(data['items'])==c['itemCount'];assert sha(ROOT/c['download'])==c['sourceSha256']
 assert [s['page'] for s in data['slides']]==list(range(1,c['pageCount']+1))
 if c['id'] in source_by_id:
  source=Presentation(WORK/(source_by_id[c['id']]+'.pptx'));assert len(source.slides)==len(data['slides'])
  for src,slide in zip(source.slides,data['slides']):
   raw=[]
   for s in walk(src.shapes):
    if s.has_text_frame and s.text.strip():raw.append(s.text)
    if s.has_table:raw.extend('\n'.join(cell.text for cell in row.cells) for row in s.table.rows)
   assert raw==slide['sourceTexts'],('source text',c['id'],slide['page'])
   assert any(im.get('sourcePagePreview') for im in slide['images'])
 for slide in data['slides']:
  for im in slide['images']:
   assert (ROOT/im['src']).is_file();images.add(im['src'])
  for line in [slide.get('head',{}),*slide.get('lines',[])]:
   assert not re.search('[\u4e00-\u9fff]',line.get('readEn','')),('Chinese speech',c['id'],slide['page'],line)
 for item in data['items']:
  assert item['en'] and item['zh'] and 1<=item['sourcePage']<=c['pageCount']
  assert not re.search('[\u4e00-\u9fffÀ-ɏ]',item.get('readEn',item['en'])),('non-English target',c['id'],item)
  if item.get('kind')=='letter':assert item.get('assessmentSupported') is False and item['speechKey'].startswith('letter-name:')
 if c['id'] not in new_ids+updated:assert (ROOT/c['data']).read_bytes()==(BASE/c['data']).read_bytes(),('unrelated course changed',c['id'])
 pages+=c['pageCount'];items+=c['itemCount'];rows.append(dict(id=c['id'],pages=c['pageCount'],items=c['itemCount']))
for path in images:
 p=ROOT/path
 if p.suffix.lower() in ['.png','.jpg','.jpeg','.webp']:
  with Image.open(p) as im:im.verify()
original=json.loads((ROOT/'scripts/first-course-baseline.json').read_text())
greet=json.loads((ROOT/'courses/greet1.json').read_text())['items'];assert [{k:i[k] for k in ['en','zh','hint']} for i in greet]==original['LESSONS'][0]['items']
js=(ROOT/'js/data.js').read_text();sound=json.loads(js.split('const SOUND_GROUPS = ',1)[1].strip().rstrip(';'));assert sound==original['SOUND_GROUPS']
meta=json.loads(js.split('const LESSONS = ',1)[1].split(';\nconst SOUND_GROUPS = ',1)[0]);assert meta==m['courses']
routine=json.loads((ROOT/'courses/b26f-routine9.json').read_text());mapping=routine['progressMigrations'][0]['indexMap'];assert len(mapping)==39 and mapping.count(None)==1 and mapping[1] is None
assert 'quarter before seven' in routine['items'][1]['en'] and '六点四十五' in routine['items'][1]['zh']
old_inv=json.loads((ROOT/'.course-work/github-publish/assets/speech/generation-inventory.json').read_text())['items'];kept=0
for item in old_inv:
 record=item['audio'];p=ROOT/'assets/speech/clips'/(item['id']+'.mp3');assert sha(p)==record['sha256'],('old audio overwritten',item['id']);kept+=1
assert len(seen)==28 and pages==821 and items==1294
result=dict(courses=len(seen),pages=pages,items=items,sourceCoverage=True,uniqueImageFiles=len(images),downloadsVerified=len(seen),oldAudioUnchanged=kept,oldCourseDataUnchanged=len(old['courses'])-len(updated),newCourses=len(new_ids),updatedCourses=updated,progressMigrationVerified=True,publicPhonicsUnchanged=True,rows=rows,limitation='File/source checks do not prove phoneme accuracy or real Azure results.')
(WORK/'source-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False,indent=2))
