"""Local asset audit; checks file integrity, not pronunciation correctness."""
import array, concurrent.futures, hashlib, json, math, subprocess
from pathlib import Path
from build_speech import ROOT, WORK, PUBLIC, VOICE, ffmpeg, key, fingerprint

def main():
    corpus=json.loads((WORK/'corpus.json').read_text())
    refhash=hashlib.sha256((WORK/'teacher-reference.wav').read_bytes()).hexdigest()
    def audit(item):
        path=PUBLIC/'clips'/f'{item["id"]}.mp3'
        stamp=json.loads((WORK/'stamps'/f'{item["id"]}.json').read_text())
        expected_fingerprint=fingerprint(item,refhash)
        assert stamp['fingerprint']==expected_fingerprint, ('stale',item['id'])
        assert hashlib.sha256(path.read_bytes()).hexdigest()==stamp['sha256'], ('hash',item['id'])
        result=subprocess.run([ffmpeg(),'-nostdin','-v','error','-i',str(path),'-f','f32le','-ac','1','-ar','24000','-'],capture_output=True,check=True)
        assert not result.stderr, (item['id'],result.stderr)
        samples=array.array('f');samples.frombytes(result.stdout)
        assert samples and all(math.isfinite(x) for x in samples),item['id']
        peak=max(abs(x) for x in samples); rms=math.sqrt(sum(x*x for x in samples)/len(samples));duration=len(samples)/24000
        assert duration>.13 and peak>.005 and rms>.0005, (item['id'],duration,peak,rms)
        assert abs(duration-stamp['duration'])<.15, ('duration',item['id'])
        assert peak<1, ('clipping',item['id'],peak)
        # Flag possible long stalls/repetition for review; not a pronunciation judgement.
        words=len(item['spokenText'].split());flags=[]
        if duration>max(10,words*1.8+3):flags.append('long-for-text')
        if words>=5 and duration<words*.12:flags.append('short-for-text')
        return dict(id=item['id'],text=item['text'],kind=item['kind'],duration=round(duration,3),peak=round(peak,4),rms=round(rms,4),sha256=stamp['sha256'],flags=flags)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(audit,corpus['entries']))
    entries={x.get('key',key(x['text'])):x for x in corpus['entries']}
    by_audio={}
    for item,row in zip(corpus['entries'],rows):by_audio.setdefault(row['sha256'],[]).append(dict(id=item['id'],spokenText=item['spokenText']))
    duplicate_readings=[v for v in by_audio.values() if len({key(x['spokenText']) for x in v})>1]
    indexes={}
    for course,keys in corpus['courses'].items():
        clips=json.loads((PUBLIC/'indexes'/f'{course}.json').read_text())['clips']
        assert set(keys)<=clips.keys(),course
        for k in keys:assert clips[k]['src'].endswith(entries[k]['id']+'.mp3')
        indexes[course]=len(clips)
    shared=json.loads((PUBLIC/'indexes/shared.json').read_text())['clips'];assert set(corpus['soundKeys'])<=shared.keys()
    manifest=json.loads((ROOT/'courses/manifest.json').read_text());pages=items=0
    for course in manifest['courses']:
        data=json.loads((ROOT/course['data']).read_text());pages+=len(data['slides']);items+=len(data['items'])
        assert hashlib.sha256((ROOT/course['download']).read_bytes()).hexdigest()==course['sourceSha256']
    baseline=json.loads((ROOT/'scripts/first-course-baseline.json').read_text())
    current=json.loads((ROOT/'courses/greet1.json').read_text())['items']
    assert [{k:x[k] for k in ['en','zh','hint']} for x in current]==baseline['LESSONS'][0]['items']
    sound=json.loads((ROOT/'js/data.js').read_text().split('const SOUND_GROUPS = ',1)[1].strip().rstrip(';'))
    assert sound==baseline['SOUND_GROUPS']
    report=dict(total=len(rows),decoded=len(rows),allHashesMatch=True,allFingerprintsMatch=True,courses=indexes,pages=pages,practiceItems=items,soundPairs=sum(len(g['pairs']) for g in sound),downloadHashesVerified=len(manifest['courses']),bytes=sum(x.stat().st_size for x in (PUBLIC/'clips').glob('*.mp3')),flagged=[x for x in rows if x['flags']],duplicateAudioForDifferentReadings=duplicate_readings,items=rows,limitation='File/decode checks do not certify phonetic correctness or human teacher review. Duplicate bytes may also be legitimate homophones; candidates require review.')
    (WORK/'audio-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='items'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
