"""Explicit software fixtures. No Azure credentials or actual service calls."""
import array, io, json, math, os, sys, tempfile, threading, unittest, wave
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent))
import assessment
from local_server import target,decode_audio,MAX_BYTES
from text_alignment import tokens,coverage

FIXTURE={'NBest':[{'Display':'sheep','Words':[{'Word':'sheep','PronunciationAssessment':{'AccuracyScore':45,'ErrorType':'Mispronunciation'},'Phonemes':[{'Phoneme':'i','PronunciationAssessment':{'AccuracyScore':30,'NBestPhonemes':[{'Phoneme':'ɪ','Score':.8}]}}]}],'PronunciationAssessment':{'AccuracyScore':45,'FluencyScore':70}}]}

class SoftwareTests(unittest.TestCase):
    def test_reference_from_course_not_client_text(self):
        self.assertEqual(target('greet1',0),'Hello')
        self.assertEqual(target('sound',2),'sheep')
        self.assertEqual(target('sound',7),'live')
        for course,index in [('../README',0),('greet1',-1),('greet1',9999)]:
            with self.assertRaises(assessment.AssessmentError):target(course,index)
    def test_beginner_letter_reference_is_rejected_before_upload(self):
        with self.assertRaises(assessment.AssessmentError) as caught:target('b26f-letters1',0)
        self.assertEqual(caught.exception.code,'letter_assessment_unavailable')
        self.assertEqual(target('b26f-letters1',1),'Apple')
    def test_real_config_not_required_to_normalize_fixture(self):
        r=assessment.normalize_results([FIXTURE],'fixture','sheep',1)
        self.assertEqual(r['transcript'],'sheep');self.assertEqual(r['words'][0]['errorType'],'Mispronunciation')
        self.assertEqual(r['words'][0]['phonemes'][0]['alternatives'][0]['phoneme'],'ɪ')
        self.assertFalse(r['prosodyEnabled']);self.assertEqual(r['metrics']['completenessSource'],'local-word-alignment')
    def test_no_match_has_no_assessment_conclusion(self):
        r=assessment.normalize_results([],'fixture','sheep',1)
        self.assertFalse(r['usable']);self.assertEqual(r['words'],[]);self.assertIsNone(r['metrics']['accuracy'])
    def test_multiple_chunks_preserve_all_words(self):
        r=assessment.normalize_results([FIXTURE,FIXTURE],'fixture','sheep sheep',1)
        self.assertEqual(r['transcript'],'sheep sheep');self.assertEqual(len(r['words']),2)
    def test_equivalent_numbers_times_and_contractions(self):
        self.assertEqual(tokens('I’m at 8:30 a.m.'),tokens('I am at eight thirty A M'))
        self.assertEqual(tokens('12–16 guests and 200 miles'),tokens('twelve to sixteen guests and two hundred miles'))
        self.assertEqual(coverage('very very good','very good'),66.7)
    def test_no_credentials_never_create_recognizer(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(assessment.AssessmentError) as c:assessment.assess('/not/used.wav','sheep','fixture',1)
            self.assertEqual(c.exception.code,'not_configured')
    def test_sdk_continuous_adapter_short_long_and_cancel(self):
        # Explicit callback fixtures against the actual SDK adapter; no network.
        import types
        import azure.cognitiveservices.speech as sdk
        class Signal:
            def connect(self,fn):self.fn=fn
        class Future:
            def get(self):return None
        class Recognizer:
            def __init__(self,**kwargs):
                self.recognized=Signal();self.session_stopped=Signal();self.canceled=Signal();self.stopped=False;instances.append(self)
            def start_continuous_recognition_async(self):
                if not should_cancel:
                    result=types.SimpleNamespace(reason=sdk.ResultReason.RecognizedSpeech,properties={sdk.PropertyId.SpeechServiceResponse_JsonResult:json.dumps(FIXTURE)})
                    self.recognized.fn(types.SimpleNamespace(result=result));self.session_stopped.fn(None)
                else:cancel.set()
                return Future()
            def stop_continuous_recognition_async(self):self.stopped=True;return Future()
        for duration in [2,65]:
            for should_cancel in [False,True]:
                instances=[];cancel=threading.Event()
                with patch.dict(os.environ,{'AZURE_SPEECH_KEY':'TEST-NOT-A-KEY','AZURE_SPEECH_REGION':'test-region'}),patch.object(sdk,'SpeechConfig'),patch.object(sdk.audio,'AudioConfig'),patch.object(sdk,'SpeechRecognizer',Recognizer),patch.object(sdk,'PronunciationAssessmentConfig') as config:
                    if should_cancel:
                        with self.assertRaises(assessment.AssessmentError) as caught:assessment.assess('fixture.wav','sheep','fixture',duration,cancel)
                        self.assertEqual(caught.exception.code,'cancelled')
                    else:
                        result=assessment.assess('fixture.wav','sheep','fixture',duration,cancel)
                        self.assertEqual(result['words'][0]['phonemes'][0]['phoneme'],'i');self.assertTrue(result['continuous'])
                    options=json.loads(config.call_args.kwargs['json_string']);self.assertEqual(options['Granularity'],'Phoneme');self.assertFalse(options['EnableMiscue']);config.return_value.enable_prosody_assessment.assert_not_called()
                    self.assertTrue(instances[0].stopped)
    def wave_bytes(self,seconds=1,amplitude=0):
        out=io.BytesIO();signal=array.array('h',(int(amplitude*math.sin(2*math.pi*440*i/16000)) for i in range(int(seconds*16000))))
        with wave.open(out,'wb') as w:w.setparams((1,2,16000,0,'NONE','none'));w.writeframes(signal.tobytes())
        return out.getvalue()
    def test_silence_and_invalid_audio_never_reach_cloud(self):
        for data in [self.wave_bytes(),b'INVALID TEST AUDIO']:
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(assessment.AssessmentError):decode_audio(data,Path(d)/'out.wav')
    def test_wav_decode_normalizes_rate_and_channels(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'out.wav';self.assertAlmostEqual(decode_audio(self.wave_bytes(amplitude=3000),path),1,places=2)
            with wave.open(str(path)) as w:self.assertEqual(w.getframerate(),16000);self.assertEqual(w.getnchannels(),1)
    def test_overlong_audio_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(assessment.AssessmentError) as c:decode_audio(self.wave_bytes(91,3000),Path(d)/'out.wav')
            self.assertEqual(c.exception.code,'too_long')

if __name__=='__main__':unittest.main(verbosity=2)
