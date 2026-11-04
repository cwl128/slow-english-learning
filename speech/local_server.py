"""Loopback-only static preview and temporary-audio assessment gateway."""
import argparse, array, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, threading, time, wave
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from assessment import assess, configuration, AssessmentError

ROOT=Path(__file__).resolve().parents[1]
MAX_BYTES=12*1024*1024
ALLOWED_MIME={'audio/webm','audio/ogg','audio/mp4','audio/mpeg','audio/wav','audio/x-wav','audio/aac'}
FFMPEG=os.getenv('SPEECH_FFMPEG') or shutil.which('ffmpeg') or '/Applications/Downie 4.app/Contents/Resources/ffmpeg'
LOCK=threading.Lock(); REQUESTS={}; CANCELLED={}; REQUEST_LOCK=threading.Lock()

def target(course,index):
    if course=='sound':
        groups=json.loads((ROOT/'js/data.js').read_text().split('const SOUND_GROUPS = ',1)[1].strip().rstrip(';'))
        words=[p[side] for g in groups for p in g['pairs'] for side in ['a','b']]
        if not isinstance(index,int) or index<0 or index>=len(words):raise AssessmentError('invalid_item','没有找到这个辨音词。')
        return words[index]
    manifest=json.loads((ROOT/'courses/manifest.json').read_text())
    meta=next((c for c in manifest['courses'] if c['id']==course),None)
    if not meta:raise AssessmentError('invalid_course','没有找到这门课程。')
    data=json.loads((ROOT/meta['data']).read_text())
    if not isinstance(index,int) or index<0 or index>=len(data['items']):raise AssessmentError('invalid_item','没有找到这条练习。')
    item=data['items'][index]
    if item.get('kind')=='letter' or item.get('assessmentSupported') is False:raise AssessmentError('letter_assessment_unavailable','字母名称跟读只提供示范和录音回放，不进行发音评测。',422)
    return item.get('readEn',item['en'])

def decode_audio(data,path):
    source=path.parent/'input.audio';source.write_bytes(data)
    try:
        subprocess.run([FFMPEG,'-nostdin','-v','error','-y','-i',str(source),'-t','91','-ar','16000','-ac','1','-c:a','pcm_s16le',str(path)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20)
    except (subprocess.SubprocessError,OSError):raise AssessmentError('invalid_audio','这段录音暂时无法读取，请重新录音。',422)
    with wave.open(str(path),'rb') as f:
        duration=f.getnframes()/f.getframerate();samples=array.array('h',f.readframes(f.getnframes()))
    if duration>90.5:raise AssessmentError('too_long','录音不能超过90秒。',413)
    if duration<.15 or not samples:raise AssessmentError('no_speech','录音太短，可能没有录到声音，请再试一次。',422)
    peak=max(abs(v) for v in samples)/32768;rms=math.sqrt(sum(v*v for v in samples)/len(samples))/32768
    if peak<.01 or rms<.003:raise AssessmentError('no_speech','声音较轻或没有录到声音。可以靠近麦克风再试，也可以继续学习。',422)
    return duration

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT),**kwargs)
    def log_message(self,*args):pass  # Never persist user speech, text or query strings.
    def allowed_request(self,allow_navigation=False):
        host=self.headers.get('Host','')
        if host not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:return False
        origin=self.headers.get('Origin')
        navigation=allow_navigation and self.command in {'GET','HEAD'} and self.headers.get('Sec-Fetch-Mode')=='navigate' and self.headers.get('Sec-Fetch-Dest')=='document'
        # Some local browser bridges omit the port in Origin. Accept that form
        # only with the browser-controlled same-origin metadata and exact loopback host.
        bridge_origin=origin==f"http://{host.rsplit(':',1)[0]}" and self.headers.get('Sec-Fetch-Site')=='same-origin'
        return (not origin or origin==f'http://{host}' or bridge_origin) and (self.headers.get('Sec-Fetch-Site')!='cross-site' or navigation)
    def json_response(self,status,payload):
        raw=json.dumps(payload,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
        try:self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError):pass
    def error(self,e,request_id=None):self.json_response(e.status,dict(error=e.code,message=e.message,requestId=request_id))
    def do_GET(self):
        landing=unquote(urlsplit(self.path).path) in {'/','/index.html'}
        if not self.allowed_request(allow_navigation=landing):return self.error(AssessmentError('forbidden','仅限本机同源访问。',403))
        route=unquote(urlsplit(self.path).path)
        if route=='/api/health':
            c=configuration();c['ffmpegAvailable']=Path(FFMPEG).is_file() or bool(shutil.which(FFMPEG))
            return self.json_response(200,dict(localPreview=True,assessment=dict(provider='azure-pronunciation',language='en-US',prosodyEnabled=False,ready=all(c.values()),**c),privacy='录音仅在选择发音评测并配置资源后发送至 Azure；本机不持久保存。'))
        if route.startswith('/api/'):return self.error(AssessmentError('not_found','没有这个接口。',404))
        path=(ROOT/route.lstrip('/')).resolve()
        if ROOT not in path.parents and path!=ROOT:return self.send_error(404)
        parts=Path(route).parts
        if any(p.startswith('.') for p in parts) or (len(parts)>1 and parts[1] not in {'index.html','assets','courses','css','js','docs'}):return self.send_error(404)
        if path.is_dir() and path!=ROOT:return self.send_error(404)
        super().do_GET()
    def do_HEAD(self):
        landing=unquote(urlsplit(self.path).path) in {'/','/index.html'}
        if not self.allowed_request(allow_navigation=landing):return self.send_error(403)
        # Keep the same private-file policy for HEAD as for GET.
        route=unquote(urlsplit(self.path).path);p=(ROOT/route.lstrip('/')).resolve();parts=Path(route).parts
        if (ROOT not in p.parents and p!=ROOT) or any(x.startswith('.') for x in parts) or (len(parts)>1 and parts[1] not in {'index.html','assets','courses','css','js','docs'}):return self.send_error(404)
        super().do_HEAD()
    def do_POST(self):
        if not self.allowed_request():return self.error(AssessmentError('forbidden','仅限本机同源访问。',403))
        route=urlsplit(self.path).path
        if route=='/api/cancel':
            request_id=self.headers.get('X-Request-Id','')
            with REQUEST_LOCK:
                now=time.monotonic()
                for old,expiry in list(CANCELLED.items()):
                    if expiry<now:CANCELLED.pop(old,None)
                if re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',request_id) and len(CANCELLED)<128:CANCELLED[request_id]=now+180
                event=REQUESTS.get(request_id)
                if event:event.set()
            return self.json_response(200,dict(cancelled=bool(event)))
        if route!='/api/assess':return self.error(AssessmentError('not_found','没有这个接口。',404))
        request_id=self.headers.get('X-Request-Id','')
        event=None
        try:
            if not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',request_id):raise AssessmentError('invalid_request','请求编号无效。')
            try:index=int(self.headers.get('X-Item-Index',''))
            except ValueError:raise AssessmentError('invalid_item','练习编号无效。')
            reference=target(self.headers.get('X-Course-Id',''),index)
            try:size=int(self.headers.get('Content-Length','0'))
            except ValueError:raise AssessmentError('invalid_size','录音大小无效。')
            if size<=0:raise AssessmentError('empty_audio','没有收到录音，请重新录音。')
            if size>MAX_BYTES:raise AssessmentError('too_large','录音文件超过12MB，请缩短录音。',413)
            if self.headers.get('Content-Type','').split(';')[0].strip().lower() not in ALLOWED_MIME:raise AssessmentError('unsupported_audio','不支持这种录音格式，请换浏览器重试。',415)
            c=configuration()
            if not c['configured']:raise AssessmentError('not_configured','发音评测尚未配置。可以回放录音，或直接继续学习。',503)
            if not c['sdkAvailable']:raise AssessmentError('sdk_unavailable','本机需要安装 Azure Speech SDK，请查看配置指引。',503)
            if not LOCK.acquire(blocking=False):raise AssessmentError('busy','另一条录音正在评测，请稍后再试。',429)
            try:
                self.connection.settimeout(30)
                data=self.rfile.read(size)
                if len(data)!=size:raise AssessmentError('invalid_audio','录音没有传完，请重试。',422)
                event=threading.Event()
                with REQUEST_LOCK:
                    if CANCELLED.get(request_id,0)>time.monotonic():raise AssessmentError('cancelled','已取消本次评测。',409)
                    if request_id in REQUESTS:raise AssessmentError('duplicate_request','这条录音正在处理，请稍候。',409)
                    REQUESTS[request_id]=event
                with tempfile.TemporaryDirectory(prefix='silver-assess-') as temp:
                    path=Path(temp)/'audio.wav';duration=decode_audio(data,path)
                    if event.is_set():raise AssessmentError('cancelled','已取消本次评测。',409)
                    result=assess(path,reference,request_id,duration,event)
                if not event.is_set():self.json_response(200,result)
                else:self.error(AssessmentError('cancelled','已取消本次评测。',409),request_id)
            finally:LOCK.release()
        except AssessmentError as e:self.error(e,request_id)
        except Exception:self.error(AssessmentError('service_error','评测暂时失败。请检查配置和网络，可以重试或继续学习。',502),request_id)
        finally:
            if event:
                with REQUEST_LOCK:REQUESTS.pop(request_id,None)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8010);args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    print(f'本机预览：http://127.0.0.1:{args.port}/（不会发布到公网）',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
