"""Make a private rendering copy; keep the downloadable original byte-for-byte.
Canva text boxes use font metrics that differ in LibreOffice. Widen only the
translation-card heading boxes, around their original centre, without changing text.
"""
from pathlib import Path
import zipfile,xml.etree.ElementTree as E,hashlib,subprocess,os
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT/'.course-work/fall2026'
source=WORK/'07-weather.pptx';before=hashlib.sha256(source.read_bytes()).hexdigest();copy=WORK/'07-weather-display-copy.pptx'
ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
changed=[]
with zipfile.ZipFile(source) as src,zipfile.ZipFile(copy,'w',compression=zipfile.ZIP_DEFLATED) as out:
 for info in src.infolist():
  payload=src.read(info.filename)
  if info.filename in {f'ppt/slides/slide{i}.xml' for i in range(19,33)}:
   xml=E.fromstring(payload)
   for shape in xml.findall('.//p:sp',ns):
    text=''.join(t.text or '' for t in shape.findall('.//a:t',ns)).strip()
    if not text or text=='Your paragraph text':continue
    xfrm=shape.find('p:spPr/a:xfrm',ns)
    if xfrm is None:continue
    off=xfrm.find('a:off',ns);ext=xfrm.find('a:ext',ns)
    width=int(ext.get('cx'));new_width=round(width*1.6)
    off.set('x',str(max(0,int(off.get('x'))-(new_width-width)//2)));ext.set('cx',str(new_width));changed.append((info.filename,text))
   payload=E.tostring(xml,encoding='utf-8',xml_declaration=True)
  out.writestr(info,payload)
assert len(changed)==14,changed
outdir=WORK/'display-render';outdir.mkdir(exist_ok=True)
env={**os.environ,'FONTCONFIG_FILE':str(WORK/'fonts-source-sans.conf')}
subprocess.run(['soffice','-env:UserInstallation=file:///tmp/lo-beginner-display-20261103','--headless','--convert-to','pdf','--outdir',str(outdir),str(copy)],env=env,check=True,timeout=180)
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
print('Original preserved; private heading adaptations:',len(changed))
