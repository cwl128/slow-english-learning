"""Loopback gateway tests. Service results below are explicit test fixtures."""
import array,io,json,math,sys,threading,unittest,urllib.request,urllib.error,wave
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent))
import local_server as gateway
from assessment import AssessmentError

class GatewayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=gateway.ThreadingHTTPServer(('127.0.0.1',0),gateway.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.url=f'http://127.0.0.1:{cls.server.server_port}'
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,path,body=None,headers=None,method=None):
        request=urllib.request.Request(self.url+path,data=body,headers=headers or {},method=method)
        try:
            with urllib.request.urlopen(request,timeout=5) as r:return r.status,r.read(),r.headers
        except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
    def headers(self,request_id='fixture'):
        return {'Content-Type':'audio/wav','X-Course-Id':'greet1','X-Item-Index':'0','X-Request-Id':request_id}
    def audio(self):
        b=io.BytesIO();data=array.array('h',(int(3000*math.sin(2*math.pi*440*i/16000)) for i in range(16000)))
        with wave.open(b,'wb') as w:w.setparams((1,2,16000,0,'NONE','none'));w.writeframes(data.tobytes())
        return b.getvalue()
    def test_health_has_no_credentials(self):
        code,body,_=self.request('/api/health');self.assertEqual(code,200)
        self.assertIn('localPreview',json.loads(body));self.assertNotIn('AZURE_SPEECH_KEY',body.decode())
    def test_static_home_and_original_download(self):
        code,body,_=self.request('/');self.assertEqual(code,200);self.assertIn('银龄英语'.encode(),body)
        code,_,headers=self.request('/docs/weather2.pptx',method='HEAD');self.assertEqual(code,200);self.assertGreater(int(headers['Content-Length']),1000000)
    def test_private_files_and_traversal_are_not_served(self):
        for path in ['/.env','/.speech-work/corpus.json','/speech/local_server.py','/scripts/build_speech.py','/assets/%2e%2e/.speech-work/corpus.json']:
            self.assertEqual(self.request(path)[0],404,path);self.assertEqual(self.request(path,method='HEAD')[0],404,path)
    def test_cross_origin_and_rebinding_hosts_are_rejected(self):
        self.assertEqual(self.request('/api/health',headers={'Origin':'https://example.com'})[0],403)
        self.assertEqual(self.request('/api/health',headers={'Host':'evil.example'})[0],403)
    def test_external_link_can_navigate_to_home_but_not_cross_origin_api(self):
        headers={'Sec-Fetch-Site':'cross-site','Sec-Fetch-Mode':'navigate','Sec-Fetch-Dest':'document'}
        self.assertEqual(self.request('/',headers=headers)[0],200)
        self.assertEqual(self.request('/api/health',headers=headers)[0],403)
        self.assertEqual(self.request('/',headers={**headers,'Sec-Fetch-Mode':'cors'})[0],403)
    def test_local_bridge_origin_requires_same_origin_metadata(self):
        origin={'Origin':'http://127.0.0.1','Sec-Fetch-Site':'same-origin'}
        self.assertEqual(self.request('/js/app.js',headers=origin)[0],200)
        self.assertEqual(self.request('/api/health',headers=origin)[0],200)
        for site in ['same-site','cross-site']:
            self.assertEqual(self.request('/api/health',headers={**origin,'Sec-Fetch-Site':site})[0],403)
        self.assertEqual(self.request('/api/health',headers={**origin,'Origin':'https://evil.example'})[0],403)
    def test_unconfigured_rejects_without_calling_azure(self):
        with patch.object(gateway,'configuration',return_value={'configured':False,'sdkAvailable':True}),patch.object(gateway,'assess') as sdk:
            code,body,_=self.request('/api/assess',self.audio(),self.headers());self.assertEqual(code,503);self.assertEqual(json.loads(body)['error'],'not_configured');sdk.assert_not_called()
    def test_request_validation(self):
        for field,value,status in [('X-Course-Id','../../README',400),('X-Item-Index','-1',400),('X-Request-Id','invalid / id',400),('Content-Type','text/plain',415)]:
            headers=self.headers();headers[field]=value
            self.assertEqual(self.request('/api/assess',b'fixture',headers)[0],status)
        self.assertEqual(self.request('/api/assess',b'x',{**self.headers(),'Content-Length':str(gateway.MAX_BYTES+1)})[0],413)
    def test_busy_returns_retry_path(self):
        with patch.object(gateway,'configuration',return_value={'configured':True,'sdkAvailable':True}):
            gateway.LOCK.acquire()
            try:self.assertEqual(self.request('/api/assess',self.audio(),self.headers())[0],429)
            finally:gateway.LOCK.release()
    def test_cancel_before_upload_cannot_start_cloud_assessment(self):
        self.assertEqual(self.request('/api/cancel',b'',{'X-Request-Id':'cancel-before'})[0],200)
        with patch.object(gateway,'configuration',return_value={'configured':True,'sdkAvailable':True}),patch.object(gateway,'assess') as sdk:
            self.assertEqual(self.request('/api/assess',self.audio(),self.headers('cancel-before'))[0],409);sdk.assert_not_called()
    def test_fixture_response_and_temporary_file_cleanup(self):
        seen=[]
        def fixture(path,reference,request_id,duration,cancel):
            seen.append(path);self.assertTrue(path.exists());self.assertEqual(reference,'Hello')
            return {'isTestFixture':True,'requestId':request_id,'provider':'azure-pronunciation','transcript':'Hello','words':[],'usable':True}
        with patch.object(gateway,'configuration',return_value={'configured':True,'sdkAvailable':True}),patch.object(gateway,'assess',side_effect=fixture):
            code,body,_=self.request('/api/assess',self.audio(),self.headers('cleanup-fixture'));self.assertEqual(code,200);self.assertTrue(json.loads(body)['isTestFixture'])
        self.assertFalse(seen[0].exists());self.assertFalse(seen[0].parent.exists());self.assertNotIn('cleanup-fixture',gateway.REQUESTS)

if __name__=='__main__':unittest.main(verbosity=2)
