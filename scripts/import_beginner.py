"""Import nine supplied Fall-2026 PPTX snapshots; never rewrites intermediate data.
Usage: bundled-python scripts/import_beginner.py SOURCE_DIRECTORY PDF_DIRECTORY
PPTX files are read-only inputs; page images are faithful LibreOffice renders.
"""
from pathlib import Path
import ast,copy,hashlib,json,re,shutil,subprocess,sys,base64
from PIL import Image,ImageOps,ImageDraw
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from beginner_content import content
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(sys.argv[1]);PDFS=Path(sys.argv[2]);WORK=ROOT/'.course-work/fall2026'
FILES=['01-letters','02-greetings','03-numbers1-20','04-numbers20plus','05-colors','06-home','07-weather','08-body','09-routine']
NAMES=['英文字母','用英语问候','数字1—20','数字20以上','颜色','家具','天气','身体部位','日常作息']
IDS=['b26f-letters1','b26f-greetings2','b26f-numbers3','b26f-numbers4','b26f-colors5','b26f-furniture6','b26f-weather7','b26f-body8','b26f-routine9']
PAGES=[29,24,23,11,19,34,33,30,38]
SOURCES=['https://docs.google.com/presentation/d/1IrjHpodWp4CD8yaQ9NudQLWb8qULls9C3gZQC-AT3IM/edit','https://docs.google.com/presentation/d/1ygXKWyIgX1t87YAHoEHa-Nndyb_LTadJgv3U0H5pCzU/edit','https://docs.google.com/presentation/d/1ZRpWOJQfAV--4wf2wtHYGENCCal5P86IA7zPQSYNZDQ/edit','https://www.canva.com/design/DAHT34dYYMQ/RnZrOzMqwE0dQ-Iv4LPK1w/edit','https://docs.google.com/presentation/d/1bwaWUrLcotnf3Y_hpMLyMecMsRvQQYQdsVL2BnKIXRM/edit','https://docs.google.com/presentation/d/1oZp4Pag8K42LDxKAvNn2E8Iq0PbXAqti/edit','https://www.canva.com/design/DAHXoWs4gUQ/CJl9Jk6rAGbuTrr-y8VgfA/edit','https://docs.google.com/presentation/d/1s3B7FSG3SzG1wXaj7owKgVtyB5JW1AdT/edit','https://docs.google.com/presentation/d/1J17G3V5Gva11qJJGZvLwfdZq19cbXMdq/edit']
# Import only pure text-reading helpers, not the old script's top-level generator.
module=ast.parse((ROOT/'scripts/import_courses.py').read_text())
pure=ast.Module(body=[x for x in module.body if isinstance(x,ast.FunctionDef) and x.name in {'clean','is_py','split_language','parse_lines'}],type_ignores=[])
exec(compile(pure,'legacy-text-helpers','exec'))
def save(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def walk(shapes):
 for s in shapes:
  if s.shape_type==MSO_SHAPE_TYPE.GROUP:yield from walk(s.shapes)
  else:yield s

def source_rows(slide):return [s.text for s in walk(slide.shapes) if s.has_text_frame and s.text.strip()]
def english_key(s):return re.sub(r'[^a-z0-9]','',s.lower())
def generic_lines(texts):
 cleaned=[]
 for t in texts:
  t=t.replace('‹#›','').replace('Your paragraph text','').replace('Write a closing statement\nor call-to-action here.','')
  t=re.sub(r'(?:Pronounce|听起来像|音译)\s*[:：][^\n\v]*','',t,flags=re.I)
  if t.strip():cleaned.append(t)
 return parse_lines(cleaned)

def attach_references(rows,texts):
 parts=[p.strip() for t in texts for p in re.split('[\n\v]',t) if p.strip()]
 hints=re.findall(r'(?:Pronounce|听起来像|音译)\s*[:：]\s*([^\n\v]+)', '\n'.join(texts),flags=re.I)
 for j,line in enumerate(rows):
  target=re.sub(r'[^\u4e00-\u9fff]','',line.get('zh',''))
  if target:
   for pos,part in enumerate(parts):
    if re.sub(r'[^\u4e00-\u9fff]','',part)==target and pos+1<len(parts) and re.search('[À-ɏ]',parts[pos+1]) and not re.search('[\u4e00-\u9fff]',parts[pos+1]):line['py']=parts[pos+1];break
  if j==0 and hints:line['hint']='；'.join(hints)

FIXES=[(1,1,'英语课：第二课','英语课：第一课'),(4,10,'0: ninety','90: ninety'),(4,8,'He is seventy years old/ but he still plays basketball /every day.','朗读时将斜线作为停顿，不朗读斜线'),(7,11,'Today will be a downpour.','There will be a downpour today.'),(7,13,'LIGHTING（闪电）','Lightning（闪电）'),(9,35,'I have a lot of errands though. / 我有好多家务活','I have a lot of errands though. / 不过我有很多杂事要办。')]
notes={(3,17):'待核对：原页同时出现 pens 与 pencils，保留原文，不作为跟读示范。',(7,13):'网页将原词 LIGHTING（照明）修订为 Lightning（闪电）；原页图保留原文。',(4,10):'原页将 ninety 的数字写为0；网页修订为90。'}
manifest=json.loads((ROOT/'courses/manifest.json').read_text());intermediate=[c for c in manifest['courses'] if not c['id'].startswith('b26f-')]
assert len(intermediate)==8
# Original eight course JSON and original MP3 bytes are never rewritten by this importer.
new=[];audit=[];corrections=[];translations=[]
for n,(stem,cid,name,expected,url) in enumerate(zip(FILES,IDS,NAMES,PAGES,SOURCES),1):
 path=SOURCE/(stem+'.pptx');p=Presentation(path);assert len(p.slides)==expected,(stem,len(p.slides));curated=content(n)
 pdf=PDFS/(stem+'.pdf');pdf_sha=hashlib.sha256(pdf.read_bytes()).hexdigest()
 render_dir=WORK/'page-pngs'/(cid+'-'+pdf_sha[:12]);render_dir.mkdir(parents=True,exist_ok=True)
 images=sorted(render_dir.glob('page-*.png'))
 if len(images)!=expected:
  subprocess.run(['pdftoppm','-scale-to','1600','-png',str(PDFS/(stem+'.pdf')),str(render_dir/'page')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 images=sorted(render_dir.glob('page-*.png'),key=lambda x:int(x.stem.split('-')[-1]));assert len(images)==expected
 pages=[];items=[];seen=set();greeting=json.loads((ROOT/'courses/greet1.json').read_text()) if n==2 else None
 for page,slide in enumerate(p.slides,1):
  raw=source_rows(slide);rows=copy.deepcopy(curated.get(page,[]));attach_references(rows,raw)
  if n==2:
   data=copy.deepcopy(greeting['slides'][page-1]);data['sourceTexts']=raw;data['images']=[]
  else:
   if rows:
    dialogue=rows[0].get('kind')=='dialogue';data=dict(page=page,kind='dialogue' if dialogue else 'word',head={'zh':'对话练习'} if dialogue else rows[0],lines=rows if dialogue else rows[1:],sourceTexts=raw,images=[],note=notes.get((n,page),''))
   else:
    rows=generic_lines(raw);data=dict(page=page,kind='cover' if page==1 else 'activity',head={'zh':name if page==1 else '课堂内容'},lines=rows,sourceTexts=raw,images=[],note=notes.get((n,page),''))
   if not curated.get(page) and page!=1:
    first=next((ln for ln in data['lines'] if ln.get('en') or ln.get('zh')),{})
    label=first.get('zh') or first.get('en') or '课堂内容'
    is_translation=(n==6 and 13<=page<=33) or (n==7 and 18<=page<=32) or (n==8 and 18<=page<=24) or (n==9 and 17<=page<=33)
    data['head']={'zh':('翻译练习 · ' if is_translation else '')+label[:65]}
   if page==1:data['head']={'en':{'1':'The Alphabet','3':'Numbers 1–20','4':'Numbers 20+','5':'Learning the Colors!','6':'Furniture','7':'Weather','8':'Body Parts','9':'Daily Routine'}.get(str(n),''),'zh':f'初级班 · 第{n}课 · {name}'}
   if n==1 and page==1:data['lines']=[{'en':'Learning English · Introductory Class','zh':'英语初级班'}]
   if n==7 and page==33:data['lines']=[{'en':'Thank you','zh':'谢谢'}]
  for ln in [data.get('head',{}),*data.get('lines',[])]:
   if ln.get('translationNote'):translations.append(dict(courseId=cid,page=page,en=ln['en'],zh=ln['zh'],note=ln['translationNote']))
  # Complete rendered page keeps native vectors, connectors, photos and image-only exercises.
  with Image.open(images[page-1]) as im:
   im=im.convert('RGB');import io
   b=io.BytesIO();im.save(b,'WEBP',quality=86,method=4);imagebytes=b.getvalue();digest=hashlib.sha256(imagebytes).hexdigest()[:24];dest=ROOT/'assets/course-images'/('beginner-'+digest+'.webp');dest.write_bytes(imagebytes)
   data['images']=[dict(src=str(dest.relative_to(ROOT)),alt=f'初级班{name}：原课件第{page}页整页预览，保留教学图片与图标'+('（字体与换行适配）' if n==7 else ''),width=im.width,height=im.height,decorative=False,sourcePagePreview=True)]
  pages.append(data)
  if n!=2:
   for ln in curated.get(page,[]):
    if ln.get('practice') is False:continue
    en=ln.get('readEn',ln['en']);kind=ln.get('kind','vocabulary');k=english_key(en)+('::letter' if kind=='letter' else '')
    if not en or (k in seen and kind!='dialogue'):continue
    seen.add(k);item={key:value for key,value in ln.items() if key not in ['displayEn','practice']}
    if kind=='dialogue':item['en']=en
    item.update(kind=kind,sourcePage=page)
    if ln.get('translationNote'):item['note']=ln['translationNote']
    if ln.get('hint'):item['hint']=ln['hint']
    # Attach the already matched source pinyin/hints from the rendered line.
    allrows=[data.get('head',{}),*data.get('lines',[])]
    match=next((r for r in allrows if r.get('en')==ln['en']),{})
    for ref in ['hint','py']:
     if match.get(ref):item[ref]=match[ref]
    items.append(item)
 if n==2:items=copy.deepcopy(greeting['items'])
 download='docs/'+cid+'.pptx';shutil.copyfile(path,ROOT/download)
 meta=dict(id=cid,number=n,title=f'第{n}课 · {name}',name=name,titleEn=pages[0]['head'].get('en','Greetings in English'),level='beginner',term='2026-fall',pageCount=expected,itemCount=len(items),data='courses/'+cid+'.json',download=download,downloadBytes=path.stat().st_size,sourceUrl=url,sourceSha256=hashlib.sha256(path.read_bytes()).hexdigest(),snapshotDate='2026-11-03',previewMethod='pptx-font-and-heading-layout-adaptation' if n==7 else 'platform-exported-pdf',previewPdfSha256=pdf_sha)
 course_data=dict(**meta,items=items,slides=pages)
 if n==4:course_data['wordOverrides']={'read':{'speechKey':'word-context:read-past','spokenText':'red','note':'本课 have read 为过去分词，读 /rɛd/。'}}
 save(ROOT/meta['data'],course_data);new.append(meta)
 audit.append(dict(id=cid,pages=len(pages),sourceTextShapes=sum(len(x['sourceTexts']) for x in pages),sourcePageImages=len(pages),practiceItems=len(items),dialogueUtterances=sum(x['kind']=='dialogue' for x in items if 'kind' in x),unresolved=[dict(page=pg,note=note) for (course,pg),note in notes.items() if course==n and '待核对' in note]))
 # Contact sheet for source-image QA only, not part of the website.
 thumbw=300;thumbh=195;sheet=Image.new('RGB',(thumbw*4,thumbh*((expected+3)//4)), '#fff');draw=ImageDraw.Draw(sheet)
 for i,image in enumerate(images):
  with Image.open(image) as im:im.thumbnail((294,168));x=(i%4)*thumbw;y=(i//4)*thumbh;sheet.paste(im,(x,y+20));draw.text((x+5,y+3),str(i+1),fill='#111')
 sheet.save(WORK/(cid+'-contact.jpg'),quality=88)
 print(json.dumps(audit[-1],ensure_ascii=False),flush=True)
for n,page,old,newtext in FIXES:corrections.append(dict(courseId=IDS[n-1],page=page,original=old,revised=newtext))
for page in range(19,33):corrections.append(dict(courseId=IDS[6],page=page,original='Your paragraph text',revised='移除未填写的模板占位文字；原页图保留原样'))
corrections.append(dict(courseId=IDS[6],page=33,original='Write a closing statement or call-to-action here.',revised='移除模板占位文字；保留原页 Thank you'))
for c in intermediate:c.setdefault('level','intermediate')
manifest.update(courses=intermediate+new,beginnerSnapshot=dict(date='2026-11-03',sheetUrl='https://docs.google.com/spreadsheets/d/1Dq3IDYZYEznKTCEjjnRtIRE1V8VKfMtQGyVBwOpWg-8/edit?gid=50689816',pageCount=sum(PAGES),courses=IDS))
save(ROOT/'courses/manifest.json',manifest)
olddata=(ROOT/'js/data.js').read_text();sound=olddata.split('const SOUND_GROUPS = ',1)[1].strip()
(ROOT/'js/data.js').write_text('/* Independent beginner/intermediate course metadata; content loads on demand. */\nconst LESSONS = '+json.dumps(manifest['courses'],ensure_ascii=False,indent=2)+';\nconst SOUND_GROUPS = '+sound+'\n')
save(ROOT/'courses/beginner-import-audit.json',dict(snapshotDate='2026-11-03',courses=audit,totalPages=sum(PAGES),totalItems=sum(x['practiceItems'] for x in audit)))
save(ROOT/'courses/beginner-corrections.json',corrections);save(ROOT/'courses/beginner-translations.json',translations)
print('BEGINNER_IMPORT_COMPLETE',sum(PAGES),'pages;',sum(x['practiceItems'] for x in audit),'items')
