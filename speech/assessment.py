"""Azure scripted en-US assessment. No cloud calls without explicit local config."""
import importlib.util, json, os, re, threading, time
from text_alignment import coverage

def configuration():
    return dict(configured=bool(os.getenv('AZURE_SPEECH_KEY') and os.getenv('AZURE_SPEECH_REGION')),
                sdkAvailable=importlib.util.find_spec('azure.cognitiveservices.speech') is not None if importlib.util.find_spec('azure') else False)

def normalize_results(chunks, request_id, reference, elapsed):
    words=[]; texts=[]; metrics=[]
    for chunk in chunks:
        best=(chunk.get('NBest') or [{}])[0]
        if best.get('Display') or chunk.get('DisplayText'):texts.append(best.get('Display') or chunk['DisplayText'])
        elif best.get('Lexical'):texts.append(best['Lexical'])
        for word in best.get('Words',[]):
            assessment=word.get('PronunciationAssessment',{})
            phones=[]
            for phone in word.get('Phonemes',[]):
                pa=phone.get('PronunciationAssessment',{})
                phones.append(dict(phoneme=phone.get('Phoneme',''),accuracy=pa.get('AccuracyScore'),
                    alternatives=[dict(phoneme=p.get('Phoneme',''),score=p.get('Score')) for p in pa.get('NBestPhonemes',[])],
                    offset=phone.get('Offset'),duration=phone.get('Duration')))
            words.append(dict(word=word.get('Word',''),errorType=assessment.get('ErrorType','None'),accuracy=assessment.get('AccuracyScore'),phonemes=phones,
                              offset=word.get('Offset'),duration=word.get('Duration')))
        pa=best.get('PronunciationAssessment',{})
        if pa:metrics.append((max(1,len(best.get('Words',[]))),pa))
    def weighted(name):
        vals=[(n,m[name]) for n,m in metrics if isinstance(m.get(name),(int,float))]
        return round(sum(n*v for n,v in vals)/sum(n for n,_ in vals),1) if vals else None
    text=' '.join(texts).strip()
    completeness=weighted('CompletenessScore')
    source='azure' if completeness is not None else 'local-word-alignment'
    if completeness is None and text:
        completeness=coverage(reference,text)
    return dict(requestId=request_id,provider='azure-pronunciation',language='en-US',phonemeAlphabet='IPA',referenceText=reference,
                transcript=text,words=words,metrics=dict(accuracy=weighted('AccuracyScore'),fluency=weighted('FluencyScore'),completeness=completeness,completenessSource=source),
                elapsedSeconds=round(elapsed,3),usable=bool(text and words),prosodyEnabled=False)

def assess(path, reference, request_id, duration, cancel=None):
    if cancel and cancel.is_set():raise AssessmentError('cancelled','本次评测已取消。',409)
    if not configuration()['configured']:raise AssessmentError('not_configured','发音评测尚未配置。可以回放录音，或直接继续学习。',503)
    if not configuration()['sdkAvailable']:raise AssessmentError('sdk_unavailable','本机尚未安装 Azure Speech SDK，请查看配置指引。',503)
    import azure.cognitiveservices.speech as sdk
    config=sdk.SpeechConfig(subscription=os.environ['AZURE_SPEECH_KEY'],region=os.environ['AZURE_SPEECH_REGION'])
    config.speech_recognition_language='en-US';config.output_format=sdk.OutputFormat.Detailed
    audio=sdk.audio.AudioConfig(filename=str(path))
    recognizer=sdk.SpeechRecognizer(speech_config=config,audio_config=audio)
    continuous=duration>30
    # Continuous evaluation cannot calculate SDK miscue tags: align the final text separately.
    pa=sdk.PronunciationAssessmentConfig(json_string=json.dumps(dict(ReferenceText=reference,GradingSystem='HundredMark',Granularity='Phoneme',EnableMiscue=False,PhonemeAlphabet='IPA',NBestPhonemeCount=3)))
    # Deliberately do NOT enable the separately billed prosody feature.
    pa.apply_to(recognizer)
    chunks=[];failures=[];done=threading.Event();started=time.monotonic()
    def collect(event):
        result=event.result
        if result.reason==sdk.ResultReason.RecognizedSpeech:
            raw=result.properties.get(sdk.PropertyId.SpeechServiceResponse_JsonResult)
            if raw:chunks.append(json.loads(raw))
    def cancelled(event):
        if event.reason==sdk.CancellationReason.Error:failures.append('provider_error')
        done.set()
    if continuous:
        recognizer.recognized.connect(collect)
        recognizer.session_stopped.connect(lambda _:done.set())
        recognizer.canceled.connect(cancelled)
        recognizer.start_continuous_recognition_async().get()
        try:
            while not done.wait(.1):
                if cancel and cancel.is_set():raise AssessmentError('cancelled','本次评测已取消。',409)
                if time.monotonic()-started>duration+45:raise AssessmentError('timeout','评测等待时间较长，可以重试或继续学习。',504)
        finally:recognizer.stop_continuous_recognition_async().get()
    else:
        # Continuous SDK events also provide cancellable processing for short recordings.
        recognizer.recognized.connect(collect)
        recognizer.session_stopped.connect(lambda _:done.set())
        recognizer.canceled.connect(cancelled)
        recognizer.start_continuous_recognition_async().get()
        try:
            while not done.wait(.1):
                if cancel and cancel.is_set():raise AssessmentError('cancelled','本次评测已取消。',409)
                if time.monotonic()-started>duration+45:raise AssessmentError('timeout','评测等待时间较长，可以重试或继续学习。',504)
        finally:recognizer.stop_continuous_recognition_async().get()
    if failures:raise AssessmentError('provider_error','语音评测服务暂时不可用，请检查资源、区域、额度和网络后重试。',502)
    result=normalize_results(chunks,request_id,reference,time.monotonic()-started)
    if not result['usable']:raise AssessmentError('no_match','这次可能没有听清。请靠近麦克风，在安静处再试，也可以直接继续。',422)
    result['continuous']=True
    return result

class AssessmentError(Exception):
    def __init__(self,code,message,status=400):
        super().__init__(message);self.code=code;self.message=message;self.status=status
