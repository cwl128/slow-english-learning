"""Import the eight intermediate PPT snapshots. Run with bundled python-pptx/Pillow.
Usage: python scripts/import_courses.py /directory/containing/intermediate-source-N.pptx
No network or automatic Sheet synchronization. Originals are copied without modification.
"""
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from PIL import Image, ImageOps
from io import BytesIO
import hashlib, json, re, shutil, sys
ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(sys.argv[1] if len(sys.argv)>1 else '/tmp')
PREVIOUS = json.loads((ROOT/'scripts/first-course-baseline.json').read_text())
IDS = ['greet1','weather2','routine3','furniture4','summer5','table6','directions7','transport8']
TITLES = ['用英语问候','天气','日常作息','家具','暑期活动','餐桌礼仪与餐具','方向与地图','交通出行']
EN = ['Greetings in English','Weather','Daily Routine','Furniture','Summer Activities','Table Manners / Tableware','Directions & Maps','Transportation']
COUNTS = [24,42,44,31,28,33,41,38]
VOCAB_END = {2:14,3:18,4:12,5:14,6:13,7:17,8:16}
DIALOGUE = {2:(39,41),3:(41,43),4:(28,30),5:(23,26),6:(29,32),7:(38,40),8:(35,37)}
DRIVE = ['1ygXKWyIgX1t87YAHoEHa-Nndyb_LTadJgv3U0H5pCzU','1oUf3ZDjCO3F8Rvo-9QBFBb_si62j12JXdaDDRf7QhSI','1ggOJ7Eb-sWdarQopd0i5rF9G_oMc0QLw','1FoURtS9ijPaHdUpp2kM1yTFyFL8c7gA_','1CxpWY1rjz3yTnfAZVUaJrvdDOR8ALw64','1FQOSxkzNLVu3Vw6cReWx6vyDprcFtVVG','1vPoh1aUluPR4zBW2_NZcvp_Pa2DLW9Ep','1ZkWED6je-kKwUsolBbB9OrQZjg_7lJt9']
# Only explicit changes. Every replacement is recorded and source text stays available.
FIXES = {
 (2,1): [('中级班秋季第一课','第2课 · 天气'),('At the Airport','Weather'),('在机场','天气')],
 (2,6): [('week‘s','week’s')],
 (2,36): [('匹配条款','词语配对'),('Pǐpèi tiáokuǎn','Cíyǔ pèiduì'),('Fēngbào','Jùfēng')],
 (2,37): [('匹配条款','词语配对'),('Pǐpèi tiáokuǎn','Cíyǔ pèiduì'),('Fēngbào','Jùfēng')],
 (3,42): [('8 (eight) am','8 a.m.'),('8 (eight) :30 (thirty)','8:30 a.m.')],
 (4,6): [('Dēngtái dēng','Táidēng')],
 (4,8): [('tā dǎkāi zhōng huǒ, ránhòu bǎ jiān guō fàng zài lúzào shàng','Nǐ xūyào bǎ lúhuī cóng bìlú lǐ qīnglǐ diào')],
 (4,30): [('wǒ de zhuōmiàn','wǒ de chuángdiàn')],
 (5,3): [('ocean。','ocean.')],
 (5,7): [('Attending outdoor concerts and music festivals are common ways','Attending outdoor concerts and music festivals is a common way')],
 (5,14): [('我姐姐喜欢冲浪，每年夏天都会去海滩冲浪。','我的兄弟喜欢冲浪，每年夏天都会去海滩冲浪。'),('Wǒ jiějiě','Wǒ de xiōngdì')],
 (5,24): [('喜欢浮潜、皮划艇或冲浪吗？','比如浮潜、皮划艇或冲浪。')],
 (5,25): [('drive to there','drive there')],
 (6,5): [('我现在可以拿到食品账单','我现在可以拿账单了'),('Wǒ xiànzài kěyǐ huòdé shípǐn zhàngdān','Wǒ xiànzài kěyǐ ná zhàngdān le')],
 (6,30): [('请只喝水。','请给我水就好。'),('Qǐng zhǐ hē shuǐ','Qǐng gěi wǒ shuǐ jiù hǎo')],
 (6,31): [('Person 2: (Waiter/Waitress)','Person 1: (Waiter/Waitress)'),('Person 1:\nI do not','Person 2:\nI do not')],
 (6,32): [('Person 2: (Waiter/Waitress)','Person 1: (Waiter/Waitress)'),('Person 1: \nThank','Person 2: \nThank')],
 (7,9): [('回到主要街道去学校 去学校，回到大街。','要去学校，请回到主街。'),('Huí dào zhǔyào jiēdào qù xuéxiào qù xuéxiào, huí dào dàjiē.','Yào qù xuéxiào, qǐng huí dào zhǔ jiē.')],
 (7,10): [('Dìtú','Quánqiú dìngwèi xìtǒng')],
 (7,15): [('The sunsets in the west.','The sun sets in the west.')],
 (7,16): [('我用指南针告诉我 北、东、南方向,西方。','我用指南针辨别北、东、南、西的方向。'),('Wǒ yòng zhǐnánzhēn gàosù wǒ běi, dōng, nánfāng xiàng, xīfāng.','Wǒ yòng zhǐnánzhēn biànbié běi, dōng, nán, xī de fāngxiàng.')],
 (8,7): [('Subway  submerine','Subway')],
}
NOTES = {(5,25):'待核对：原文“Golden Bridge / 金桥”可能指某一座桥，暂保留原文。', (4,26):'原课件只有中文翻译题，没有单独的英文答案页；请参考第11页词汇。', (7,13):'原文将 Massachusetts 描述为美国北部，具体区域表达待核对；保留原文。'}
corrections=[]

def clean(s):return re.sub(r'\s+',' ',s.replace('\u200b','')).strip()
def walk(shapes):
 for s in shapes:
  if s.shape_type==MSO_SHAPE_TYPE.GROUP:yield from walk(s.shapes)
  else:yield s

def is_py(s):
 return bool(re.search('[À-ɏ]',s)) or bool(re.match(r'^(Wa,|Chuán keyi|yonglai yunshu|Honglivdeng|Kaicheshi|Rì Chang)',s))

def split_language(s):
 """Retain bilingual content, keeping trailing Chinese pinyin out of English TTS."""
 s=clean(s)
 h=re.search('[\u4e00-\u9fff]',s)
 if not h:return ('py' if is_py(s) else 'en',s,'')
 en=s[:h.start()].rstrip(' :：/')
 zh=s[h.start():]
 # Pinyin after Chinese: only split a suffix containing diacritics, not GPS etc.
 py=''
 m=re.search(r'(?:\s+|(?<=[。.!?？！]))([A-Za-zÀ-ɏ][^\u4e00-\u9fff]*)$',zh)
 if m and is_py(m.group(1)):
  py=m.group(1).strip();zh=zh[:m.start()].strip()
 return ('mixed' if en else 'zh',en+'\0'+zh if en else zh,py)

def parse_lines(texts):
 lines=[]
 for raw in texts:
  for part in re.split('[\n\v]',raw):
   if not clean(part):continue
   kind,s,py=split_language(part)
   if kind=='py':
    if lines:lines[-1]['py']=clean(lines[-1].get('py','')+' '+s)
    else:lines.append({'en':'','zh':'','py':s})
   elif kind=='mixed':
    en,zh=s.split('\0')
    # When a mixed line is just a Chinese list label (A/B etc), don't speak it.
    if re.fullmatch(r'[A-E][。.]?',en):zh=en+' '+zh;en=''
    lines.append({'en':en,'zh':zh,'py':py})
   elif kind=='zh':
    if lines and not lines[-1].get('zh'):
     lines[-1]['zh']=s
     if py:lines[-1]['py']=py
    elif lines and not lines[-1].get('py'):
     lines[-1]['zh']=lines[-1].get('zh','')+s
    else:lines.append({'en':'','zh':s,'py':py})
   else:
    # A new English paragraph before translation continues an unfinished sentence.
    if lines and lines[-1].get('en') and not lines[-1].get('zh') and not lines[-1].get('py'):
     lines[-1]['en']=clean(lines[-1]['en']+' '+s)
    else:lines.append({'en':s,'zh':'','py':''})
 return lines

def strip_annotations(s):
 s=re.sub(r'\([^)]*\)','',s)
 return clean(s).replace('。','.').replace('‘','’').rstrip(' :：')

def vocab(texts):
 lines=parse_lines(texts)
 # Parenthesized phonetics belong to the preceding head, not an extra sentence.
 for l in lines:l['readEn']=strip_annotations(l.get('en',''))
 return lines

def dialogue(texts):
 text='\n'.join(texts)
 segments=re.split(r'(?i)(?=Person\s*\d+(?:\s*[:：])?\s)',text)
 lines=[]
 for seg in segments:
  m=re.match(r'(?is)Person\s*(\d+)\s*[:：]?\s*(.*)',seg.strip())
  if not m:continue
  speaker='Person '+m[1]
  body=re.sub(r'^\(Waiter/Waitress\)\s*','',m[2])
  parsed=parse_lines([body])
  en=clean(' '.join(l.get('en','') for l in parsed))
  zh=clean(''.join(l.get('zh','') for l in parsed))
  py=clean(' '.join(l.get('py','') for l in parsed))
  if en:lines.append({'en':speaker+': '+en,'readEn':en.replace('。','.'),'zh':zh,'py':py})
 return lines

# Reuse already processed pictures across pages/courses and subsequent imports.
image_cache={}
def image_key(s):
 return hashlib.sha256(s.image.blob + repr((s.crop_left,s.crop_top,s.crop_right,s.crop_bottom,s.rotation)).encode()).hexdigest()
for cid,n in zip(IDS,range(1,9)):
 existing=ROOT/'courses'/f'{cid}.json'
 if existing.exists():
  old=json.loads(existing.read_text())
  pp=Presentation(SOURCE/f'intermediate-source-{n}.pptx')
  for sl,oldsl in zip(pp.slides,old['slides']):
   pics=[s for s in walk(sl.shapes) if s.shape_type==MSO_SHAPE_TYPE.PICTURE]
   for sh,im in zip(pics,oldsl['images']):image_cache[image_key(sh)]=im
manifest=[];report=[]
for n,(cid,title,expected) in enumerate(zip(IDS,TITLES,COUNTS),1):
 source=SOURCE/f'intermediate-source-{n}.pptx'
 p=Presentation(source);assert len(p.slides)==expected
 slides=[];items=[];seen=set()
 for page,sl in enumerate(p.slides,1):
  shapes=list(walk(sl.shapes));texts=['\n'.join(pa.text for pa in s.text_frame.paragraphs if pa.text.strip()) for s in shapes if s.has_text_frame and s.text.strip()]
  original=list(texts)
  for before,after in FIXES.get((n,page),[]):
   matched=any(before in t for t in texts)
   assert matched,(n,page,before)
   texts=[t.replace(before,after) for t in texts]
   corrections.append({'courseId':cid,'page':page,'original':before,'revised':after})
  slide={'page':page,'sourceTexts':original,'images':[],'note':NOTES.get((n,page),'')}
  if n==1:
   slide.update(PREVIOUS['PPT_SLIDES'][page-1])
   # Chinese pinyin already separated in legacy material except this label.
   if page==5:slide['lines'][0]['zh']='我的名字';slide['lines'][0]['py']='Wǒ de míngzì'
   if page==12:
    slide['head']={'en':'Response','zh':'回复'}
    slide['lines']=[{'en':'I am ___','zh':'我是……（选择以下单词之一）'}]
    slide['note']='原图标注了情绪名称，请结合老师示范选择适合 I am … 的表达。'
    corrections.append({'courseId':cid,'page':page,'original':'旧网页以 fine / great / happy / tired / not well 代替图片词卡','revised':'恢复原课件 I am ___ 提示与原始情绪图片；第一课15条练习不变'})
   if page==23:slide['note']='扫描原课件二维码可加入英语群。'
  elif DIALOGUE[n][0]<=page<=DIALOGUE[n][1]:
   slide.update(kind='dialogue',head={'zh':'对话练习'},lines=dialogue(texts))
  elif 3<=page<=VOCAB_END[n]:
   lines=vocab(texts);assert len(lines)>=2,(n,page,lines)
   slide.update(kind='word',head=lines[0],lines=lines[1:])
  else:
   lines=[line for text in texts for line in parse_lines([text])]
   if page==1:slide.update(kind='cover',head={'en':EN[n-1],'zh':f'第{n}课 · {title}'},lines=lines)
   else:slide.update(kind='activity',head={'zh':'翻译练习' if page>VOCAB_END[n] and page<DIALOGUE[n][0]-1 else '课堂内容'},lines=lines)
  if n>1 and slide['kind']=='activity':
   meaningful=[l for l in slide['lines'] if l.get('en') or l.get('zh')]
   label=' · '.join(filter(None,[meaningful[0].get('en',''),meaningful[0].get('zh','')])) if meaningful else '课堂内容'
   slide['head']={'zh':('翻译练习 · ' if page>VOCAB_END[n] and page<DIALOGUE[n][0]-1 else '')+label}
  if n==5 and page==28:
   slide.update(kind='image',head={'en':'Have a great Summer Vacation!','zh':'暑假祝福'},lines=[],note='本页原文在图片内：Have a great Summer Vacation!（祝您暑假愉快！）')
  if n==2 and page in (36,37):
   slide['head']={'en':'Match the terms','zh':'词语配对'}
   slide['lines']=[{'en':x,'zh':''} for x in ['Sunny','Foggy','Hurricane','Windy','Lightning']] + [{'en':'','zh':x} for x in ['A. 大风','B. 阳光明媚' if page==37 else 'B. 阳光','C. 大雾','D. 闪电','E. 飓风']]
  if n==2 and page==37:
   slide['note']='原课件连线答案：Sunny → B；Foggy → C；Hurricane → E；Windy → A；Lightning → D。'
  context=slide.get('head',{}).get('zh') or slide.get('head',{}).get('en') or title
  for k,s in enumerate(shapes):
   if s.shape_type!=MSO_SHAPE_TYPE.PICTURE:continue
   cachekey=image_key(s)
   if cachekey in image_cache:
    prior=image_cache[cachekey];name=Path(prior['src']).name
    iw,ih=prior['width'],prior['height']
   else:
    im=Image.open(BytesIO(s.image.blob));im=ImageOps.exif_transpose(im)
    if im.mode not in ['RGB','RGBA']:im=im.convert('RGBA' if 'transparency' in im.info else 'RGB')
    w,h=im.size
    crop=(round(w*s.crop_left),round(h*s.crop_top),round(w*(1-s.crop_right)),round(h*(1-s.crop_bottom)))
    if crop[2]>crop[0] and crop[3]>crop[1]:im=im.crop(crop)
    if s.rotation:im=im.rotate(-s.rotation,expand=True)
    im.thumbnail((1600,1600),Image.Resampling.LANCZOS)
    buf=BytesIO();im.save(buf,'WEBP',quality=86,method=4,lossless=(n==1 and page==23))
    data=buf.getvalue();name=hashlib.sha256(data).hexdigest()[:20]+'.webp';(ROOT/'assets/course-images'/name).write_bytes(data)
    iw,ih=im.size;image_cache[cachekey]={'src':'assets/course-images/'+name,'width':iw,'height':ih}
   decorative=(s.width>=p.slide_width*.92 and s.height>=p.slide_height*.92) or (s.width<p.slide_width*.14 and s.height<p.slide_height*.27)
   alt=f'{context}：原课件第{page}页插图'
   if n==5 and page==28:alt='彩色 Summer 字母、太阳和孩子们，英文祝福 Have a great Summer Vacation!'
   if n==1 and page==12:alt='情绪词卡片：FEAR 恐惧、CURIOSITY 好奇、CUNNING 狡黠、SADNESS 悲伤、DELIGHT 喜悦、ANGER 愤怒、LAUGHTER 大笑、CRY 哭。'
   if n==1 and page==23:alt='原课件英语学习群微信二维码'
   slide['images'].append({'src':'assets/course-images/'+name,'alt':alt,'width':iw,'height':ih,'decorative':decorative})
  if n>1 and (slide['kind']=='word' or slide['kind']=='dialogue'):
   practice=([slide['head']]+slide['lines']) if slide['kind']=='word' else slide['lines']
   for line in practice:
    en=line.get('readEn') or strip_annotations(line.get('en',''))
    en=re.sub(r'^Person\s*\d+\s*:\s*','',en)
    zh=line.get('zh','')
    assert en and zh,(n,page,line)
    # slash order variants/translation answer pages do not create duplicate items.
    key=re.sub(r'[^a-z0-9]','',en.lower())
    if key in seen and slide['kind'] != 'dialogue':continue
    seen.add(key);items.append({'en':en,'zh':zh,'sourcePage':page,'note':slide.get('note',''),'kind':'dialogue' if slide['kind']=='dialogue' else 'vocabulary' if line is slide['head'] else 'example'})
  if n==2 and page==36:
   # New term introduced by the matching activity, not by the vocabulary section.
   # The original connector on page37 establishes Lightning -> D (闪电).
   items.append({'en':'Lightning','zh':'闪电','sourcePage':36,'kind':'vocabulary','note':'词语配对；原课件第37页给出对应答案。'})
  slides.append(slide)
 if n==1:
  items=PREVIOUS['LESSONS'][0]['items']
  # Preserve all fifteen original practice strings and order.
  refs=[6,7,8,9,10,4,11,12,13,14,16,15,22,22,17]
  items=[dict(item,sourcePage=refs[i]) for i,item in enumerate(items)]
 download='docs/第一课-Greetings-in-English.pptx' if n==1 else f'docs/{cid}.pptx'
 if n>1:shutil.copyfile(source,ROOT/download)
 file=ROOT/download
 entry={'id':cid,'number':n,'title':f'第{n}课 · {title}','name':title,'titleEn':EN[n-1],'pageCount':expected,'itemCount':len(items),'data':'courses/'+cid+'.json','download':download,'downloadBytes':file.stat().st_size,'sourceUrl':f'https://docs.google.com/presentation/d/{DRIVE[n-1]}/edit','sourceSha256':hashlib.sha256(file.read_bytes()).hexdigest()}
 course=dict(entry,items=items,slides=slides)
 (ROOT/'courses'/f'{cid}.json').write_text(json.dumps(course,ensure_ascii=False,indent=2)+'\n')
 manifest.append(entry)
 report.append({'id':cid,'pages':len(slides),'rawTextShapes':sum(len(s['sourceTexts']) for s in slides),'pictures':sum(len(s['images']) for s in slides),'practiceItems':len(items),'dialogueUtterances':sum(i.get('kind')=='dialogue' for i in items),'notes':[{'page':s['page'],'note':s['note']} for s in slides if '待核对' in s['note'] or (n,s['page'])==(4,26)]})
# Keep compressed WebP bitmaps in independently loadable SVG image containers.
# This allows a single Git tree submission of static resources without altering pixels.
import base64
for entry in manifest:
 course_path=ROOT/entry['data'];data=json.loads(course_path.read_text())
 for slide in data['slides']:
  for picture in slide['images']:
   bitmap=ROOT/picture['src']
   if bitmap.suffix=='.svg':continue
   encoded=base64.b64encode(bitmap.read_bytes()).decode('ascii')
   svg_path=bitmap.with_suffix('.svg')
   width,height=picture['width'],picture['height']
   svg_path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><image width="{width}" height="{height}" xlink:href="data:image/webp;base64,{encoded}"/></svg>\n')
   picture['src']=str(svg_path.relative_to(ROOT))
 course_path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
(ROOT/'courses/manifest.json').write_text(json.dumps({'snapshotDate':'2026-10-03','sheetUrl':'https://docs.google.com/spreadsheets/d/1Dq3IDYZYEznKTCEjjnRtIRE1V8VKfMtQGyVBwOpWg-8/edit?gid=0','courses':manifest},ensure_ascii=False,indent=2)+'\n')
(ROOT/'courses/corrections.json').write_text(json.dumps(corrections,ensure_ascii=False,indent=2)+'\n')
(ROOT/'courses/import-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
(ROOT/'js/data.js').write_text('/* Course manifest only. Lesson content is fetched on demand; phonics stays public. */\nconst LESSONS = '+json.dumps(manifest,ensure_ascii=False,indent=2)+';\nconst SOUND_GROUPS = '+json.dumps(PREVIOUS['SOUND_GROUPS'],ensure_ascii=False,indent=2)+';\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
