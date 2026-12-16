/* Unit fixtures only: these never claim to be real Azure or microphone results. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {webcrypto}=require('node:crypto');
const Feedback=require('../js/english-feedback.js');
let passed=0;
async function check(name,fn){await fn();passed++;process.stdout.write('PASS '+name+'\n');}
function environment(saved={}) {
  const nodes=new Map();const calls=[];const instances=[];
  function node(tag='div') {return {tagName:tag,children:[],hidden:false,textContent:'',value:'',checked:true,disabled:false,open:false,style:{},dataset:{},classList:{add(){},remove(){}},replaceChildren(...v){this.children=v;},append(...v){this.children.push(...v);},addEventListener(){},removeAttribute(k){delete this[k];},setAttribute(k,v){this[k]=v;},focus(){},close(){this.open=false;},showModal(){this.open=true;},load(){},pause(){},add(){}};}
  function el(selector) {if(selector.startsWith('dialog[open]'))return null;if(selector.includes('.audio-note'))selector='#audio-note';if(!nodes.has(selector))nodes.set(selector,node());return nodes.get(selector);}
  const ctx={console,Blob,URL,AbortController,CustomEvent:class{},crypto:webcrypto,location:{hostname:'127.0.0.1'},setTimeout,clearTimeout,setInterval,clearInterval,queueMicrotask,Date,Map,Set,Option:class{},scrollTo(){},addEventListener(){},calls,instances,
    document:{querySelector:el,querySelectorAll(){return[];},createElement:node,createTextNode:t=>({textContent:t}),addEventListener(){},dispatchEvent(){},documentElement:{style:{setProperty(){}}}},
    localStorage:{getItem:k=>saved[k]??null,setItem:(k,v)=>{saved[k]=v;}},
    fetch:async(url)=>{calls.push(url);return {ok:true,json:async()=>url==='/api/health'?{localPreview:true,assessment:{ready:false,configured:false}}:{}};},
    navigator:{mediaDevices:{getUserMedia:async()=>{const track={stopped:false,stop(){this.stopped=true;}};ctx.lastTrack=track;return {getTracks:()=>[track]};}},userAgent:'Unit fixture'},
    MediaRecorder:class {constructor(){this.state='inactive';this.mimeType='audio/webm';}start(){this.state='recording';}stop(){this.state='inactive';queueMicrotask(()=>{this.ondataavailable?.({data:new Blob(['UNIT TEST AUDIO'],{type:'audio/webm'})});this.onstop?.();});}},
    SpeechRecognition:class {start(){}abort(){}stop(){queueMicrotask(()=>this.onend?.());}},
    speechSynthesis:{getVoices:()=>[],addEventListener(){},cancel(){},speak(u){calls.push('browser-speech');queueMicrotask(()=>u.onend?.());}},
    SpeechSynthesisUtterance:class {constructor(text){this.text=text;}},
    Audio:class {constructor(src){this.src=src;instances.push(this);}pause(){this.paused=true;}load(){}removeAttribute(k){delete this[k];}play(){return Promise.resolve();}}
  };
  ctx.window=ctx;vm.createContext(ctx);
  for(const file of ['data.js','speech-services.js','english-feedback.js','audio-output.js','app.js','course.js','sound.js'])vm.runInContext(fs.readFileSync(path.join(__dirname,'../js',file),'utf8'),ctx,{filename:file});
  const run=code=>vm.runInContext(code,ctx);
  run(`currentLesson={...LESSONS[0],items:[{en:'How are you?',zh:'你好吗？'},{en:'Thank you.',zh:'谢谢。'}],slides:[]};totalItems=2;screen='practice';currentIndex=0;progress={index:0,reviewed:[],started:true,pptIndex:0};`);
  return {ctx,run,el,calls,instances};
}

(async()=>{
 await check('大小写、标点和弯引号等价',()=>assert.equal(Feedback.align('I’m fine.','i am fine!').changes.length,0));
 await check('数字、时间和 a.m. 等价',()=>assert.equal(Feedback.align('I wake up at 8:30 a.m.','I wake up at eight thirty A M').changes.length,0));
 await check('数字范围与百位数等价',()=>assert.equal(Feedback.align('12–16 guests and 200 miles','twelve to sixteen guests and two hundred miles').changes.length,0));
 await check('漏词按顺序对齐',()=>assert.equal(Feedback.align('How are you?','How you').changes[0].expected,'are'));
 await check('多读单词被保留',()=>assert.equal(Feedback.align('Thank you','Thank you very much').changes.filter(x=>x.type==='extra').length,2));
 await check('重复次数不能按词集合放过',()=>assert.equal(Feedback.align('very very good','very good').changes.length,1));
 await check('词序不同可检测',()=>assert.equal(Feedback.align('How are you','you are how').reordered,true));
 await check('识别词相同仍能出现音素建议',()=>{const x=Feedback.suggestions({transcript:'sheep',words:[{word:'sheep',errorType:'Mispronunciation',accuracy:42,phonemes:[{phoneme:'i',accuracy:30}]}]},'sheep');assert.equal(x.diff.changes.length,0);assert.equal(x.suggestions[0].kind,'sound');});
 await check('单词标记正常但音素较低时仍给温和声音建议',()=>assert.equal(Feedback.suggestions({transcript:'ship',words:[{word:'ship',errorType:'None',phonemes:[{phoneme:'ɪ',accuracy:40}]}]},'ship').suggestions[0].kind,'sound'));
 await check('仅文字不同不会伪造发音错误',()=>assert.equal(Feedback.suggestions({transcript:'how you',words:[]},'How are you').suggestions[0].kind,'text'));
 await check('建议最多两处且同词不重复',()=>assert.equal(Feedback.suggestions({transcript:'one two',words:['one','two','three'].map(word=>({word,errorType:'Mispronunciation'}))},'one two three four').suggestions.length,2));
 await check('未配置 Azure 仍能录音回放且不上传',async()=>{const e=environment();await e.run('SpeechServices.init()');await e.run('startRecording()');await e.run('finishRecording()');assert.equal(e.calls.includes('/api/assess'),false);assert.match(e.el('#feedback-msg').textContent,/尚未配置/);assert.equal(e.el('#btn-play-mine').hidden,false);assert.equal(e.ctx.lastTrack.stopped,true);});
 await check('关闭录音分析不调用识别服务',async()=>{const e=environment();e.run('settings.recognition=false');await e.run('startRecording()');await e.run('finishRecording()');assert.equal(e.calls.includes('/api/assess'),false);assert.match(e.el('#feedback-msg').textContent,/回放/);});
 await check('浏览器模式明确仅文字识别',async()=>{const e=environment();e.run('settings.analysisMode="browser"');await e.run('startRecording()');e.run(`rec.recognition.onresult({resultIndex:0,results:[Object.assign([{transcript:'how you'}],{isFinal:true})]})`);await e.run('finishRecording()');assert.match(e.el('#feedback-msg').textContent,/不能判断发音/);assert.equal(e.el('#assessment-details').hidden,true);});
 await check('迟到麦克风权限会停止轨道',async()=>{const e=environment();let release;e.ctx.navigator.mediaDevices.getUserMedia=()=>new Promise(r=>release=r);const p=e.run('startRecording()');e.run('stopRecSoft()');const track={stopped:false,stop(){this.stopped=true;}};release({getTracks:()=>[track]});await p;assert.equal(track.stopped,true);assert.equal(e.run('rec'),null);});
 await check('麦克风拒绝提供继续路径',async()=>{const e=environment();e.ctx.navigator.mediaDevices.getUserMedia=async()=>{throw Object.assign(new Error(),{name:'NotAllowedError'});};await e.run('startRecording()');assert.match(e.el('#support-note').textContent,/没有获准/);assert.equal(e.el('#record-idle').hidden,false);});
 await check('跨句后的评测结果不得覆盖界面',async()=>{const e=environment();await e.run('SpeechServices.init()');e.run('SpeechServices.health.assessment.ready=true');let resolve;e.ctx.resolveAssessment=()=>new Promise(r=>resolve=r);e.run('SpeechServices.assess=()=>resolveAssessment()');await e.run('startRecording()');const finish=e.run('finishRecording()');await new Promise(r=>setImmediate(r));e.el('#recognized-text').textContent='NEW SENTENCE';e.run('stopRecSoft();currentIndex=1');resolve({transcript:'OLD',words:[],metrics:{}});await finish;assert.equal(e.el('#recognized-text').textContent,'NEW SENTENCE');});
 await check('评测失败不伪造分数或音素',async()=>{const e=environment();await e.run('SpeechServices.init()');e.run('SpeechServices.health.assessment.ready=true;SpeechServices.assess=async()=>{throw new Error("服务测试失败，可以继续学习")};');await e.run('startRecording()');await e.run('finishRecording()');assert.match(e.el('#feedback-msg').textContent,/服务测试失败/);assert.equal(e.el('#assessment-details').hidden,true);assert.equal(e.el('#btn-play-mine').hidden,false);});
 await check('测试反馈始终有测试标识，不显示百分制总分',()=>{const e=environment();e.ctx.fixture={isTestFixture:true,transcript:'How are you?',words:[{word:'How',errorType:'Mispronunciation',accuracy:35,phonemes:[{phoneme:'aʊ',accuracy:30,alternatives:[{phoneme:'oʊ',score:.8}]}]}],metrics:{fluency:45,completeness:100}};e.run('showAssessmentFeedback(fixture)');assert.equal(e.el('#assessment-test-note').hidden,false);assert.equal(e.el('#assessment-details').hidden,false);assert.equal(e.el('#feedback-words').children.length,2);assert.doesNotMatch(e.el('#feedback-msg').textContent,/分|合格|标准/);});
 await check('千问停止播放会结束 Promise 并清理音源',async()=>{const e=environment();const promise=e.run('playTeachingAudio({src:"test.mp3",duration:1},.65,speakToken)');assert.equal(e.instances[0].playbackRate,.65);assert.equal(e.instances[0].preservesPitch,true);e.run('stopSpeaking()');assert.equal(await promise,false);assert.equal(e.instances[0].src,undefined);});
 await check('千问音频失败会明确回退浏览器声音',async()=>{const e=environment();e.run('SpeechServices.clip=async()=>({src:"bad.mp3",duration:1})');const promise=e.run('speakText("Hello")');await new Promise(r=>setImmediate(r));e.instances[0].onerror();assert.equal(await promise,true);assert.equal(e.calls.includes('browser-speech'),true);});
 await check('课程切换时，迟到音频索引不得开始播放',async()=>{const e=environment();let resolve;e.ctx.defer=()=>new Promise(r=>resolve=r);e.run('SpeechServices.clip=()=>defer()');const p=e.run('speakText("Hello")');e.run('stopSpeaking()');resolve({src:'old.mp3',duration:1});assert.equal(await p,false);assert.equal(e.instances.length,0);});
 await check('旧字号、语速、声音设置和第一课进度可迁移',()=>{const e=environment({'yl-en-settings':JSON.stringify({speed:'0.65',fontScale:'1.28',voiceURI:'old-voice',recognition:false}),'yl-en-progress-v1':JSON.stringify({lessonId:'greet1',index:3,reviewed:[0,1],started:true})});assert.equal(e.run('settings.speed'),'0.65');assert.equal(e.run('settings.voiceURI'),'old-voice');assert.equal(e.run('courseProgress.courses.greet1.index'),3);});
 await check('取消评测保留录音且迟到结果不覆盖提示',async()=>{const e=environment();await e.run('SpeechServices.init()');e.run('SpeechServices.health.assessment.ready=true');let resolve;e.ctx.deferAssessment=()=>new Promise(r=>resolve=r);e.run('SpeechServices.assess=()=>deferAssessment()');await e.run('startRecording()');const finish=e.run('finishRecording()');await new Promise(r=>setImmediate(r));assert.ok(e.run('recordingBlob.size')>0);e.run('cancelAssessmentKeepRecording()');assert.ok(e.run('recordingBlob.size')>0);assert.equal(e.el('#btn-play-mine').hidden,false);assert.match(e.el('#feedback-msg').textContent,/已取消/);resolve({transcript:'LATE',words:[],metrics:{}});await finish;assert.match(e.el('#feedback-msg').textContent,/已取消/);assert.notEqual(e.el('#recognized-text').textContent,'LATE');});
 await check('辨音评测使用指定词，文字相同仍可显示音素疑点',async()=>{const e=environment();e.run('screen="sound"');e.el('#sound-enable-assessment').checked=true;e.el('#sound-assessment-word').value='2';await e.run('SpeechServices.init()');e.run('SpeechServices.health.assessment.ready=true');e.ctx.fixture={isTestFixture:true,transcript:'sheep',words:[{word:'sheep',errorType:'Mispronunciation',phonemes:[{phoneme:'i',accuracy:30}]}],metrics:{}};e.run('SpeechServices.assess=async(blob,session)=>{if(session.courseId!=="sound"||session.itemIndex!==2||session.reference!=="sheep")throw Error("wrong target");return fixture;}');await e.run('startRecording("sound")');await e.run('finishRecording()');assert.equal(e.el('#sound-record-result').hidden,false);assert.equal(e.el('#sound-assessment-test-note').hidden,false);assert.equal(e.el('#sound-assessment-details').hidden,false);assert.match(e.el('#sound-feedback-msg').textContent,/疑点/);assert.equal(e.el('#sound-play-mine').hidden,false);});
 await check('辨音换题会隔离迟到评测，仍保留20秒录音规则',async()=>{const e=environment();e.run('screen="sound"');e.el('#sound-enable-assessment').checked=true;e.el('#sound-assessment-word').value='2';await e.run('SpeechServices.init()');e.run('SpeechServices.health.assessment.ready=true');let resolve;e.ctx.deferSound=()=>new Promise(r=>resolve=r);e.run('SpeechServices.assess=()=>deferSound()');await e.run('startRecording("sound")');const finish=e.run('finishRecording()');await new Promise(r=>setImmediate(r));e.run('stopRecSoft()');e.el('#sound-recognized-text').textContent='NEW';resolve({transcript:'OLD',words:[],metrics:{}});await finish;assert.equal(e.el('#sound-recognized-text').textContent,'NEW');});
 await check('无浏览器语音合成仍可播放千问静态音频',async()=>{const e=environment();e.run('delete window.speechSynthesis;SpeechServices.clip=async()=>({src:"qwen.mp3",duration:1})');const playing=e.run('speakText("Hello")');await new Promise(r=>setImmediate(r));e.instances[0].onended();assert.equal(await playing,true);});
 await check('无录音支持时显示听读继续路径，不申请权限',async()=>{const e=environment();e.ctx.navigator.mediaDevices=undefined;await e.run('startRecording()');assert.equal(e.run('rec'),null);assert.equal(e.el('#btn-record').disabled,true);assert.match(e.el('#support-note').textContent,/自己跟读.*下一句/);});
 await check('待核听音频在播放前及结束后都明确提醒',async()=>{const e=environment();e.run('SpeechServices.clip=async()=>({src:"review.mp3",duration:1,reviewNote:"待老师核听"})');const playing=e.run('speakText("use")');await new Promise(r=>setImmediate(r));assert.match(e.el('#audio-note').textContent,/待老师核听/);e.instances[0].onended();await playing;assert.match(e.el('#audio-note').textContent,/待老师核听/);});
 await check('字母A独立音频键与冠词a分离',async()=>{const e=environment();e.ctx.letterItem={en:'A a',readEn:'A',speechKey:'letter-name:a',kind:'letter',zh:'字母A'};e.run('currentLesson.items[0]=letterItem');e.ctx.seenKeys=[];e.run('SpeechServices.clip=async(text,id,key)=>{seenKeys.push({text,key});return null}');await e.run('speakText(teachingInput(getCurrentItem()))');assert.equal(e.ctx.seenKeys[0].key,'letter-name:a');assert.equal(e.ctx.seenKeys[0].text,'A');assert.equal(e.run('practiceWords(getCurrentItem()).length'),1);});
 await check('字母名称只录音回放，即使服务已就绪也不上传',async()=>{const e=environment();e.ctx.letterItem={en:'A a',readEn:'A',speechKey:'letter-name:a',kind:'letter',zh:'字母A'};e.run('currentLesson.items[0]=letterItem');await e.run('SpeechServices.init()');e.run('SpeechServices.health.assessment.ready=true;setSupportNote()');assert.equal(e.el('#chk-recognition').disabled,true);assert.match(e.el('#assessment-status').textContent,/不进行发音评测/);await e.run('startRecording()');assert.equal(e.run('rec.analyze'),false);await e.run('finishRecording()');assert.equal(e.calls.includes('/api/assess'),false);assert.equal(e.el('#btn-play-mine').hidden,false);assert.equal(e.el('#feedback-words').children.length,1);assert.match(e.el('#feedback-words').children[0].textContent,/字母 A/);});
 await check('过去分词read逐词键与显示文本分开',()=>{const e=environment();e.run('currentLesson.wordOverrides={read:{speechKey:"word-context:read-past",spokenText:"red"}}');const words=e.run('practiceWords({en:"I have read thirty books"})');assert.equal(words[2].text,'read');assert.equal(words[2].speechKey,'word-context:read-past');});
 await check('旧中级班与新初级班的进度同时保留',()=>{const stored={'yl-en-progress-v2':JSON.stringify({version:2,lastCourseId:'b26f-letters1',courses:{greet1:{index:4,reviewed:[0,1],started:true},'b26f-letters1':{index:6,reviewed:[0],started:true}}})};const e=environment(stored);assert.equal(e.run('courseProgress.courses.greet1.index'),4);assert.equal(e.run('courseProgress.courses["b26f-letters1"].index'),6);assert.equal(e.run('courseProgress.lastCourseId'),'b26f-letters1');});
 await check('时间缩写逐词播放使用字母名称而非冠词',()=>{const e=environment();const words=e.run('practiceWords({en:"At 8 a.m. and 9 p.m."})');assert.deepEqual(Array.from(words,w=>typeof w==='string'?w:w.speechKey),['At','8','letter-name:a','letter-name:m','and','9','letter-name:p','letter-name:m']);assert.equal(words[2].letterName,true);});
 await check('打开网页先选班级，不自动加载旧课程',()=>{const e=environment();e.run('init()');assert.equal(e.run('screen'),'classes');assert.equal(e.run('selectedLevel'),null);assert.equal(e.calls.some(x=>String(x).startsWith('courses/')),false);});
 await check('初级与中级目录互不混放，换班级停止当前播放',()=>{const e=environment();function ids(n){return [...(n.children||[]).flatMap(x=>ids(x)),...(n.dataset?.course?[n.dataset.course]:[])];}e.run('openClass("beginner")');const beginner=ids(e.el('#course-catalog'));assert.ok(beginner.length>=9);for(const id of beginner)assert.equal(e.run('LESSONS.find(x=>x.id==='+JSON.stringify(id)+').level'),'beginner');e.run('openClass("intermediate")');const intermediate=ids(e.el('#course-catalog'));assert.ok(intermediate.length>=8);for(const id of intermediate)assert.equal(e.run('LESSONS.find(x=>x.id==='+JSON.stringify(id)+').level'),'intermediate');e.run('chooseClass()');assert.equal(e.run('screen'),'classes');assert.equal(e.run('selectedLevel'),null);});
 await check('音量设置可保存并迁移，原字号语速不变',()=>{const e=environment({'yl-en-settings':JSON.stringify({volume:240,speed:'0.65',fontScale:'1.28'})});assert.equal(e.run('settings.volume'),240);assert.equal(e.run('settings.speed'),'0.65');e.run('changeVolume(300)');assert.equal(e.run('AudioOutput.volume'),300);assert.equal(e.el('#volume-control').value,'300');});
 await check('源句更新只移除该句完成记录，未改句与页码保留',()=>{const e=environment();e.run('courseProgress.courses.test={index:1,reviewed:[0,1,2],started:true,pptIndex:4};');const p=e.run('normalizeProgress({id:"test",contentVersion:"new",items:[1,2,3],slides:[1,2,3,4,5],progressMigrations:[{from:[null],indexMap:[0,null,2]}]})');assert.deepEqual(Array.from(p.reviewed),[0,2]);assert.equal(p.index,1);assert.equal(p.pptIndex,4);assert.equal(p.contentVersion,'new');});
 await check('更新过的进度再次打开不会重复迁移',()=>{const e=environment();e.run('courseProgress.courses.test={contentVersion:"new",index:1,reviewed:[0,1,2],started:true,pptIndex:0};');const p=e.run('normalizeProgress({id:"test",contentVersion:"new",items:[1,2,3],slides:[1],progressMigrations:[{from:[null],indexMap:[0,null,2]}]})');assert.deepEqual(Array.from(p.reviewed),[0,1,2]);});
 await check('每课显示真实页数、下载地址、续学位置与末组段数',()=>{
   const e=environment();
   for (const meta of e.run('LESSONS')) {
     const lesson=JSON.parse(fs.readFileSync(path.join(__dirname,'..',meta.data),'utf8'));
     e.ctx.lessonUnderTest=lesson;
     e.run('currentLesson=lessonUnderTest; totalItems=currentLesson.items.length; progress={index:1,started:true,reviewed:[0],pptIndex:0};showScreen("home")');
     assert.equal(e.el('#home-title-en').textContent,meta.titleEn);
     assert.equal(e.el('#ppt-menu-note').textContent,lesson.slides.length+' 页');
     assert.equal(e.el('#practice-menu-note').textContent,lesson.items.length+' 句');
     assert.equal(e.el('#ppt-download').href,meta.download);
     assert.ok(fs.existsSync(path.join(__dirname,'..',meta.download)));
     assert.equal(e.el('#btn-start-practice span').textContent,'继续学习');
     assert.match(e.el('#home-progress').textContent,/第 1 组，第 2 句/);
     e.run('enterPractice(progress.index,{play:false})');
     assert.equal(e.el('#phrase-en').textContent,lesson.items[1].en);
     assert.equal(e.el('#practice-steps').children.filter(x=>x.className==='filled').length,2);
     assert.equal(e.el('#btn-next span').textContent,'下一句');
     e.run('enterPractice(totalItems-1,{play:false})');
     assert.equal(e.el('#practice-steps').children.length,(lesson.items.length-1)%5+1);
     assert.equal(e.el('#btn-next span').textContent,'完成本组');
   }
 });
 await check('中断朗读后恢复播放按钮，旧朗读不会覆盖新状态',async()=>{
   const e=environment();
   e.run('SpeechServices.clip=async()=>({src:"test.mp3",duration:1})');
   const first=e.run('speakWholePhrase()');
   await new Promise(r=>setImmediate(r));
   const button=e.el('#btn-say-phrase');
   assert.equal(button.dataset.playing,'true');
   e.run('stopSpeaking()');
   assert.equal(button.dataset.playing,'false');
   const second=e.run('speakWholePhrase()');
   await first;
   assert.equal(button.dataset.playing,'true');
   e.run('showScreen("lesson")');
   await second;
   assert.equal(button.dataset.playing,'false');
   assert.equal(e.el('#btn-back-lesson').hidden,true);
   assert.equal(e.el('#btn-help').hidden,false);
 });
 await check('跟读页的语速和音量显示与设置一致',()=>{
   const e=environment();
   e.run('settings.speed="0.95"; changeVolume(260); updateSettingsUI()');
   assert.equal(e.el('#practice-rate').textContent,'（常速）');
   assert.equal(e.el('#btn-volume')['aria-label'],'音量 260%');
 });
 process.stdout.write(`\n${passed} speech unit checks passed. Fixtures are not real Azure results.\n`);
})().catch(error=>{console.error(error);process.exitCode=1;});
