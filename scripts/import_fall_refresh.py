"""Import the accessible November Fall-2026 source snapshot into the static site.
Read-only PPTX/PDF inputs remain in the ignored work directory; originals are copied unchanged.
"""
from pathlib import Path
import ast,copy,hashlib,io,json,re,shutil,subprocess,sys
from PIL import Image,ImageDraw
from pptx import Presentation
from fall2026_content import content
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'.course-work/update-20261115'
DATE='2026-11-16'
BASE=WORK/'baseline'
ns=ast.parse((ROOT/'scripts/import_courses.py').read_text())
pure=ast.Module(body=[x for x in ns.body if isinstance(x,ast.FunctionDef) and x.name in {'clean','is_py','split_language','parse_lines'}],type_ignores=[])
exec(compile(pure,'source-language-helpers','exec'))

def save(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def walk(shapes):
 for sh in shapes:
  if sh.shape_type==6:yield from walk(sh.shapes)
  else:yield sh

def pages_from(path):
 out=[]
 for n,sl in enumerate(Presentation(path).slides,1):
  texts=[]
  for sh in walk(sl.shapes):
   if sh.has_text_frame and sh.text.strip():texts.append(sh.text)
   if sh.has_table:texts.extend('\n'.join(cell.text for cell in row.cells) for row in sh.table.rows)
  out.append(dict(page=n,texts=texts))
 return out

def normalize(text):return re.sub(r'[^a-z0-9]','',str(text).lower())
def chinese(text):return re.sub(r'[^\u4e00-\u9fff]','',text)
def prepared_rows(rows,raw):
 result=copy.deepcopy(rows)
 for row in result:
  if row.get('translationNote')=='网页补充译文' and chinese(row.get('zh','')) and chinese(row['zh']) in chinese('\n'.join(raw)):
   row.pop('translationNote')
  if row.get('translationNote') and 'note' not in row:row['note']=row['translationNote']
 return result

NOISE=re.compile(r'^(?:\d+(?:\s*/\s*\d+)?|INTERMEDIATE ENGLISH.*|RESTAURANT\s*PRESENTATION|HOME|ABOUT|CONTENT|OTHERS|By[: ]+.*|Presented by.*)$',re.I)
def generic(raw,page):
 cleaned=[]
 for text in raw:
  parts=[p for p in re.split('[\n\v]',text) if p.strip() and not NOISE.fullmatch(p.strip())]
  if parts:cleaned.append('\n'.join(parts))
 rows=parse_lines(cleaned)
 for row in rows:
  en=row.get('en','')
  row['practice']=False
  # Cloze questions and unfinished grammar notation are visual exercises, not pronunciation targets.
  if re.search(r'_{2,}|\(\s*\)|\(.*?/.*?\)|[-—]{3,}|\bsth\b|\bverb-ing\b|\+\s*-?ing',en,re.I):row['readEn']=''
  if page==1 and en and ('By ' in en or 'Vocabulary' in en):row['readEn']=''
 return rows

SPECS=[
 ('i26f-airport1',1,'在机场','At the Airport','airport','canva-airport','https://www.canva.com/design/DAHTWy7fOJg/I1Ix56vUSUFGWFgdVuAV1w/edit','B6'),
 ('i26f-shopping2',2,'购物','Shopping','shopping','google-1MnpH0zZwVwR9dv_xcoBPIQFKu2x-r9m0','https://docs.google.com/presentation/d/1MnpH0zZwVwR9dv_xcoBPIQFKu2x-r9m0/edit','C6'),
 ('i26f-restaurant3',3,'餐厅','At a Restaurant','restaurant','canva-restaurant','https://www.canva.com/design/DAHUwg68iG8/2lgT7EF6GVTIe4Px0WGRRQ/edit','D6'),
 ('i26f-transport4',4,'交通出行','Transportation','transportation','google-19-y7Cpl1oHQL1qRNTygWWWTeaK_LgVc8','https://docs.google.com/presentation/d/19-y7Cpl1oHQL1qRNTygWWWTeaK_LgVc8/edit','E6'),
 ('i26f-doctor5',5,'看医生与药房','At the Doctor and Pharmacy','doctor','google-1oTQYLj5AmokkZB1aPeev1Vf9tdWXwc4CcS7cXPUD7VU','https://docs.google.com/presentation/d/1oTQYLj5AmokkZB1aPeev1Vf9tdWXwc4CcS7cXPUD7VU/edit','F6'),
 ('i26f-hobbies8',8,'兴趣爱好与休闲','Hobbies and Free Time','hobbies','google-1XT7Q9NcKk__MA5FetCWKn1_QfYXD2vII','https://docs.google.com/presentation/d/1XT7Q9NcKk__MA5FetCWKn1_QfYXD2vII/edit','I6'),
 ('i26f-present9',9,'一般现在时','Present Simple','present-simple','canva-present-simple','https://www.canva.com/design/DAHYhO51Ipc/7rRLtDU9eazTWj8G1L6lpw/edit','J6'),
 ('i26f-past10',10,'一般过去时','Past Tense','past','google-1ehKVGRmm8b_uwlbWtckIs30QviQ6fGC71LNattkBwF4','https://docs.google.com/presentation/d/1ehKVGRmm8b_uwlbWtckIs30QviQ6fGC71LNattkBwF4/edit','K6'),
 ('i26f-future11',11,'一般将来时','The Future Tense','future','canva-future','https://www.canva.com/design/DAHaHfL8AHM/2cceQ62vF4PpJiRP7Qczxg/edit','L6'),
 ('b26f-holidays10',10,'度假','Vacation','vacation','canva-holidays','https://www.canva.com/design/DAHZb3zsmLc/LtqaYXy_3ZOsco4qTCgM5Q/edit','L18'),
 ('b26f-food11',11,'食物','Food','food','canva-food','https://www.canva.com/design/DAHapBeQuNI/53btgwSuhYQn4fXPrH5ylg/edit','M18'),
]
FIXES=[
 ('i26f-airport1',4,'Ter-min-al','Terminal','正常拼写；原音节拆分保留在原文'),
 ('i26f-airport1',14,'Cus-toms','Customs','正常拼写；原音节拆分保留在原文'),
 ('i26f-restaurant3',9,'Would you like your drink with alcohol or non-alcohol?','Would you like your drink with or without alcohol?','修正不完整的对比表达'),
 ('i26f-restaurant3',12,'Would you like sparkiling or still?','Would you like sparkling or still water?','修正拼写并明确原中文所指的水'),
 ('i26f-present9',4,'She goes to the park（他去公园。）','She goes to the park.（她去公园。）','修正人称翻译'),
 ('i26f-present9',5,'Success---successes（第三人称动词变化）','success为名词，successes为名词复数','原例句保留；注明不能用作动词第三人称规则'),
 ('i26f-present9',7,'He studies english everyday','He studies English every day.','语言名大写；every day表示每天'),
 ('i26f-present9',9,'She enjoys reading books（他喜欢读书。）','She enjoys reading books.（她喜欢读书。）','修正人称翻译'),
 ('i26f-past10',2,'cooked (cookt), wash (washt), watch (watcht)','cooked, washed, watched','正常拼写与发音记忆写法分开'),
 ('i26f-past10',3,'play(playd), clean(cleand), call(calld)','played, cleaned, called','正常过去式与发音记忆写法分开'),
 ('i26f-past10',4,'want(wanttd), start(starttd), visit(visittd)；过去式读td','wanted, started, visited；词尾/t/或/d/后读/ɪd/','修正过去式拼写和发音标记'),
 ('i26f-past10',5,'need(needdid)；过去式读did','needed；-ed读/ɪd/','修正过去式拼写和发音标记'),
 ('i26f-past10',12,'I studied until the midnight.','I studied until midnight.','midnight前不加定冠词'),
 ('i26f-future11',2,'things which iare anticipated','things which are anticipated','修正iare拼写'),
 ('i26f-future11',3,'He will/is going to Paris next week.','He will go to Paris next week. / He is going to Paris next week.','原will分支缺少实义动词'),
 ('i26f-future11',13,'the simple past tense in these forms','the simple future tense in these forms','当前课主题是将来时'),
 ('i26f-doctor5',7,'pharmacist          Pharmacist','Pharmacist','去除重复显示'),
 ('i26f-doctor5',16,'The doctor gave me a thorough examination. Thur rou thorough thur o examination exam ination examination','The doctor gave me a thorough examination.','发音笔记保留在原文，不混入英文朗读'),
 ('i26f-doctor5',19,'3 speaking practice activities','2 speaking practice activities','正文只有两段对话练习'),
 ('b26f-food11',19,'It is red cow meat.','It is red meat from a cow.','明确原中文所指：牛肉是红肉'),
 ('b26f-routine9',3,'I wake up at 7 o’clock every morning. / 我每天早上七点醒来。','I wake up at a quarter before seven every morning. / 我每天早上六点四十五分醒来。','同步源课件新英文，并修正仍为七点的旧中文'),
]
NOTES={
 ('i26f-present9',5):'success是名词，successes是复数；此例不是动词第三人称变化。',
 ('i26f-past10',2):'词尾为清辅音（/t/除外）时，-ed通常读/t/；网页使用正常过去式拼写。',
 ('i26f-past10',3):'词尾为元音或浊辅音（/d/除外）时，-ed通常读/d/。',
 ('i26f-past10',4):'词尾为/t/或/d/时，-ed读/ɪd/。原课件的记忆写法保留在原文中。',
 ('i26f-past10',5):'needed的-ed读/ɪd/；发音记忆拼写不作为英语单词朗读。',
 ('i26f-past10',19):'待核对：原答案页未覆盖前页的全部空格。网页保留原题与答案，不补写缺失答案。',
 ('i26f-future11',6):'原例句“My friends are graduating this year.”用现在进行时表示已安排的将来；保留此用法。',
 ('i26f-future11',8):'原练习含时间表、已安排事项和持续到将来的情况，可能涉及不同将来表达；未给出唯一答案，网页不补写。',
 ('i26f-future11',10):'待核对：sleep over通常指留宿；若原意为睡过头，应为oversleep。此句保留原图，不列为跟读示范。',
 ('i26f-doctor5',18):'待核对：原对话笼统回答药物“没有副作用”，不能作为用药建议；保留原文，不列为跟读示范。',
 ('b26f-holidays10',1):'课程表主题为Holidays，课件正文为Vacation（度假），网页按正文命名。',
 ('b26f-food11',17):'本页含随堂英文片段。网页只将明确的完整例句和词汇列为跟读，其余笔记保留于原图和原文。',
}

def render_images(stem,pdf,count):
 folder=WORK/'render-cache'/(stem+'-'+digest(pdf)[:12]);folder.mkdir(parents=True,exist_ok=True)
 images=sorted(folder.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
 if len(images)!=count:
  subprocess.run(['pdftoppm','-scale-to','1600','-png',str(pdf),str(folder/'page')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
  images=sorted(folder.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
 assert len(images)==count,(stem,len(images),count)
 return images

def picture(path,cid,page):
 with Image.open(path) as im:
  im=im.convert('RGB');b=io.BytesIO();im.save(b,'WEBP',quality=86,method=4);raw=b.getvalue();name='refresh-'+hashlib.sha256(raw).hexdigest()[:24]+'.webp';dest=ROOT/'assets/course-images'/name
  if not dest.exists():dest.write_bytes(raw)
  return dict(src=str(dest.relative_to(ROOT)),alt=f'{cid}：原课件第{page}页完整教学图',width=im.width,height=im.height,decorative=False,sourcePagePreview=True)

def contact(stem,images):
 out=Image.new('RGB',(1200,195*((len(images)+3)//4)),'white');draw=ImageDraw.Draw(out)
 for i,p in enumerate(images):
  with Image.open(p) as im:
   im.thumbnail((294,168));x=i%4*300;y=i//4*195;out.paste(im,(x,y+22));draw.text((x+6,y+4),str(i+1),fill='black')
 out.save(WORK/(stem+'-contact.jpg'),quality=88)

manifest=json.loads((BASE/'courses/manifest.json').read_text());old=copy.deepcopy(manifest['courses']);new=[];audit=[];translations=[]
for meta in old:
 if meta.get('level')=='intermediate':meta['term']='2026-summer'
for cid,number,name,en,stem,file_stem,url,cell in SPECS:
 source=WORK/(file_stem+'.pptx');pdf=WORK/(file_stem+'.pdf');raw_pages=pages_from(source);curated=content(stem,raw_pages)
 images=render_images(stem,pdf,len(raw_pages));pages=[];items=[];seen=set()
 for raw,image in zip(raw_pages,images):
  page=raw['page'];rows=prepared_rows(curated.get(page,generic(raw['texts'],page)),raw['texts'])
  if cid=='i26f-future11' and page==13:
   for row in rows:
    for key in ['en','readEn']:row[key]=row.get(key,'').replace('the simple past tense','the simple future tense')
  if cid=='i26f-doctor5' and page==19:
   for row in rows:
    for key in ['en','readEn']:row[key]=row.get(key,'').replace('3 speaking practice activities','2 speaking practice activities')
  head={'en':en,'zh':name} if page==1 else {'zh':('对话练习' if rows and rows[0].get('kind')=='dialogue' else rows[0].get('zh') or rows[0].get('en','课堂内容'))[:85] if rows else '看图复习'}
  slide=dict(page=page,kind='cover' if page==1 else 'dialogue' if rows and rows[0].get('kind')=='dialogue' else 'activity',head=head,lines=rows,sourceTexts=raw['texts'],images=[picture(image,name,page)],note=NOTES.get((cid,page),''))
  pages.append(slide)
  for row in rows:
   if row.get('translationNote'):translations.append(dict(courseId=cid,page=page,en=row['en'],zh=row['zh'],note=row['translationNote']))
  for row in prepared_rows(curated.get(page,[]),raw['texts']):
   if row.get('practice') is False or not row.get('en'):continue
   k=row.get('speechKey') or normalize(row.get('readEn',row['en']))
   if not k or k in seen and row.get('kind')!='dialogue':continue
   seen.add(k)
   item={key:value for key,value in row.items() if key not in ['practice','displayEn']}
   item['sourcePage']=page;items.append(item)
  if page in [1,len(raw_pages)]:print('PAGE_RENDERED',cid,page,flush=True)
 download='docs/'+cid+'.pptx';shutil.copyfile(source,ROOT/download)
 meta=dict(id=cid,number=number,title=f'第{number}课 · {name}',name=name,titleEn=en,level='beginner' if cid.startswith('b26f') else 'intermediate',term='2026-fall',pageCount=len(pages),itemCount=len(items),data='courses/'+cid+'.json',download=download,downloadBytes=source.stat().st_size,sourceUrl=url,sourceSha256=digest(source),snapshotDate=DATE,previewMethod='platform-exported-pdf',previewPdfSha256=digest(pdf),sheetCell=cell,contentVersion=DATE)
 save(ROOT/meta['data'],dict(**meta,items=items,slides=pages));new.append(meta)
 contact(file_stem,images)
 audit.append(dict(id=cid,pages=len(pages),items=len(items),sourceSha256=meta['sourceSha256'],imageOnlyPages=[p['page'] for p in raw_pages if not p['texts']],sourceTextShapes=sum(len(p['texts']) for p in raw_pages),nativePdf=True))
 print('COURSE_IMPORTED',cid,len(pages),'pages',len(items),'items',flush=True)

# Existing course with confirmed source edits: preserve 39 item positions, unmark only the changed sentence.
cid='b26f-routine9';data=json.loads((BASE/'courses'/f'{cid}.json').read_text());meta=next(m for m in old if m['id']==cid)
stem='google-1J17G3V5Gva11qJJGZvLwfdZq19cbXMdq';source=WORK/(stem+'.pptx');pdf=WORK/(stem+'.pdf');raw_pages=pages_from(source)
images=render_images('routine-refresh',pdf,len(raw_pages));old_items=copy.deepcopy(data['items']);changed=[3,4,5,6,8,9]
old_en='I wake up at 7 o’clock every morning.';new_en='I wake up at a quarter before seven every morning.'
for i,row in enumerate(data['items']):
 if row['en']==old_en:row.update(en=new_en,readEn=new_en,zh='我每天早上六点四十五分醒来。',py='',note='源课件英文已更新；网页将原中文七点修正为六点四十五分。')
for slide,raw in zip(data['slides'],raw_pages):
 slide['sourceTexts']=raw['texts']
 if slide['page'] in changed:slide['images']=[picture(images[slide['page']-1],'初级班日常作息',slide['page'])]
 for row in [slide.get('head',{}),*slide.get('lines',[])]:
  if row.get('en')==old_en:row.update(en=new_en,readEn=new_en,zh='我每天早上六点四十五分醒来。',py='')
 if slide['page']==3:slide['note']='源课件新英文为七点前一刻，即6:45；原中文仍写七点，网页已修正。'
meta.update(sourceSha256=digest(source),downloadBytes=source.stat().st_size,snapshotDate=DATE,contentVersion=DATE,previewMethod='platform-exported-pdf',previewPdfSha256=digest(pdf))
data.update(**meta);data['progressMigrations']=[{'from':['2026-11-03',None],'indexMap':[next((j for j,n in enumerate(data['items']) if normalize(n.get('readEn',n['en']))==normalize(v.get('readEn',v['en']))),None) for v in old_items]}]
save(ROOT/meta['data'],data);shutil.copyfile(source,ROOT/meta['download']);contact('routine-refresh',images)
manifest['courses']=old+new
manifest['fallRefresh']={'date':DATE,'sheetUrl':'https://docs.google.com/spreadsheets/d/1Dq3IDYZYEznKTCEjjnRtIRE1V8VKfMtQGyVBwOpWg-8/edit?gid=50689816','newCourses':[m['id'] for m in new],'updatedCourses':[cid],'omittedSources':[{'cells':['G6','H6'],'topic':'Home & Neighborhood','url':'https://drive.google.com/file/d/1QkVxVjCLw3UpeAfDw2AYOWhJfy3dQYTG/view','reason':'当前账号无访问权限；相同PDF被两次课程共用，未放置空入口'},{'cells':['M6'],'topic':'Present Continuous','url':'https://docs.google.com/presentation/d/1yX5q5autwjheE8YYDmZVbHK91TfWJW27/edit','reason':'当前账号无访问权限；用户选择暂不加入'}]}
save(ROOT/'courses/manifest.json',manifest)
sound=(ROOT/'js/data.js').read_text().split('const SOUND_GROUPS = ',1)[1].strip()
(ROOT/'js/data.js').write_text('/* Stable course metadata, separated by class and term. */\nconst LESSONS = '+json.dumps(manifest['courses'],ensure_ascii=False,indent=2)+';\nconst SOUND_GROUPS = '+sound+'\n')
save(ROOT/'courses/fall-refresh-audit.json',dict(date=DATE,newCourses=audit,updatedCourses=[dict(id=cid,changedPages=changed,itemCount=len(data['items']),progressIndexMap=data['progressMigrations'][0]['indexMap'])],totalCourses=len(manifest['courses']),totalPages=sum(m['pageCount'] for m in manifest['courses']),totalItems=sum(m['itemCount'] for m in manifest['courses']),omittedSources=manifest['fallRefresh']['omittedSources']))
save(ROOT/'courses/fall-refresh-corrections.json',[dict(courseId=c,page=p,original=o,revised=n,reason=r) for c,p,o,n,r in FIXES]);save(ROOT/'courses/fall-refresh-translations.json',translations)
print('FALL_REFRESH_COMPLETE',len(manifest['courses']),'courses',sum(m['pageCount'] for m in manifest['courses']),'pages',sum(m['itemCount'] for m in manifest['courses']),'items',flush=True)
