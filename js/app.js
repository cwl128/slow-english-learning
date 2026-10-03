/* Eight independent local learning records; five items per group, optional recording. */
"use strict";
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
const escapeHtml = text => String(text).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const tokenize = text => text.match(/[A-Za-z]+(?:['’‘-][A-Za-z]+)*|\d+(?::\d+)?(?:[-–]\d+)?/g) || [];
const GROUP_SIZE = 5;
const DEFAULT_SETTINGS = {speed:"0.8", fontScale:"1", autoSpeak:true, hint:false, voiceURI:"", recognition:true};
let storageAvailable = true;
function readStored(key) {
  try { return JSON.parse(localStorage.getItem(key) || "null"); }
  catch { storageAvailable = false; return null; }
}
const oldSettings = readStored("yl-en-settings") || {};
const settings = {...DEFAULT_SETTINGS};
for (const key of ["speed", "fontScale"]) {
  const allowed = key === "speed" ? ["0.65","0.8","0.95"] : ["1","1.14","1.28"];
  if (allowed.includes(String(oldSettings[key]))) settings[key] = String(oldSettings[key]);
}
for (const key of ["autoSpeak", "recognition"]) if (typeof oldSettings[key] === "boolean") settings[key] = oldSettings[key];
if (typeof oldSettings.voiceURI === "string") settings.voiceURI = oldSettings.voiceURI;
const legacyProgress = readStored("yl-en-progress-v1");
const savedCourses = readStored("yl-en-progress-v2");
const courseProgress = {version:2, lastCourseId:"greet1", courses:{}};
if (savedCourses?.version === 2 && savedCourses.courses && typeof savedCourses.courses === "object") {
  for (const lesson of LESSONS) if (savedCourses.courses[lesson.id]) courseProgress.courses[lesson.id] = savedCourses.courses[lesson.id];
  if (LESSONS.some(l => l.id === savedCourses.lastCourseId)) courseProgress.lastCourseId = savedCourses.lastCourseId;
}
if (!courseProgress.courses.greet1 && legacyProgress?.lessonId === "greet1") courseProgress.courses.greet1 = legacyProgress;
let currentLesson = {...LESSONS[0], items:[], slides:[]};
let totalItems = 0;
let progress = {index:0, reviewed:[], started:false, pptIndex:0};
let currentIndex = 0;
let courseLoadToken = 0;
let courseLoading = false;
const courseCache = new Map();
function normalizeProgress(lesson) {
  const old = courseProgress.courses[lesson.id] || {};
  return {lessonId:lesson.id,
    index:Number.isInteger(old.index) && old.index >= 0 && old.index < lesson.items.length ? old.index : 0,
    reviewed:Array.isArray(old.reviewed) ? [...new Set(old.reviewed.filter(i => Number.isInteger(i) && i >= 0 && i < lesson.items.length))] : [],
    started:old.started === true,
    pptIndex:Number.isInteger(old.pptIndex) && old.pptIndex >= 0 && old.pptIndex < lesson.slides.length ? old.pptIndex : 0};
}
async function selectCourse(id) {
  const meta = LESSONS.find(l => l.id === id);
  if (!meta) return;
  stopSpeaking(); stopRecSoft();
  const token = ++courseLoadToken;
  courseLoading = true; showScreen("home");
  $("#course-status").textContent = "正在打开「" + meta.title + "」…";
  try {
    let lesson = courseCache.get(id);
    if (!lesson) {
      const response = await fetch(meta.data + "?v=20261003-courses1");
      if (!response.ok) throw new Error("course load failed");
      lesson = await response.json();
      if (lesson.id !== id || lesson.items.length !== meta.itemCount || lesson.slides.length !== meta.pageCount) throw new Error("invalid course");
      courseCache.set(id, lesson);
    }
    if (token !== courseLoadToken) return;
    currentLesson = lesson; totalItems = lesson.items.length;
    progress = normalizeProgress(lesson); currentIndex = progress.index;
    courseProgress.lastCourseId = id; courseLoading = false; saveProgress();
    $("#course-status").textContent = "已打开「" + meta.title + "」，请选择复习方式。";
    showScreen("home");
  } catch {
    if (token !== courseLoadToken) return;
    courseLoading = false; renderHome();
    $("#course-status").textContent = "这课暂时没有打开，请检查网络，再点课程重试。";
  }
}
function returnHome() {
  ++courseLoadToken; courseLoading = false;
  $("#course-status").textContent = ""; showScreen("home");
}
function renderCatalog() {
  const catalog = $("#course-catalog"); catalog.replaceChildren();
  for (const meta of LESSONS) {
    const button = document.createElement("button"); button.type = "button";
    button.className = "course-choice"; button.dataset.course = meta.id;
    button.setAttribute("aria-pressed", String(meta.id === currentLesson.id));
    const record = courseProgress.courses[meta.id];
    button.innerHTML = '<b>' + escapeHtml(meta.title) + '</b><span>' + meta.pageCount + ' 页课件 · ' + meta.itemCount + ' 条跟读</span><small>' + (record?.started ? '已复习 ' + new Set(Array.isArray(record.reviewed) ? record.reviewed.filter(i => Number.isInteger(i) && i>=0 && i<meta.itemCount) : []).size + ' 条' : '从这里开始') + '</small>';
    button.addEventListener("click", () => selectCourse(meta.id)); catalog.append(button);
  }
}
let screen = "home";
let completedGroup = 0;
let speakToken = 0;
let pendingSpeech = null;
let currentUtterance = null;
let activeAudio = null;
let activeAudioURL = null;
let voicesCache = [];
let recVersion = 0;
let rec = null;
let recordingBlob = null;
let soundRecordingBlob = null;

function storeValue(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); }
  catch { storageAvailable = false; }
  updateStorageNote();
}
function saveSettings() { storeValue("yl-en-settings", settings); }
function saveProgress() {
  courseProgress.courses[currentLesson.id] = progress;
  storeValue("yl-en-progress-v2", courseProgress);
}
function updateStorageNote() {
  const note = $("#storage-note");
  if (note) note.textContent = storageAvailable ? "学习位置只保存在这台设备上。" : "浏览器无法保存进度，本次仍可正常复习；下次可能需要重新选句子。";
}
function getRate() { return Number(settings.speed); }
function getCurrentItem() { return currentLesson.items[currentIndex]; }
function groupOf(index) { return Math.floor(index / GROUP_SIZE); }

/* 取消时主动结束等待，确保整课／逐词播放不会在后台继续。 */
function stopSpeaking() {
  speakToken++;
  if (pendingSpeech) pendingSpeech(false);
  pendingSpeech = null;
  currentUtterance = null;
  if (window.speechSynthesis) { try { window.speechSynthesis.cancel(); } catch {} }
  if (activeAudio) { activeAudio.pause(); activeAudio = null; }
  if (activeAudioURL) { URL.revokeObjectURL(activeAudioURL); activeAudioURL = null; }
  $$(".is-speaking").forEach(el => el.classList.remove("is-speaking"));
}
const NOVELTY_VOICE_RE = /Albert|Bad News|Bahh|Basso|Bells|Boing|Bubbles|Cellos|Deranged|Fred|Good News|Hysterical|Jester|Junior|Kathy|Organ|Ralph|Trinoids|Whisper|Zarvox/i;
function refreshVoices() {
  voicesCache = window.speechSynthesis ? speechSynthesis.getVoices().filter(v => /^en/i.test(v.lang) && !NOVELTY_VOICE_RE.test(v.name)) : [];
  voicesCache.sort((a,b) => Number(!/Google US|Natural|Samantha/i.test(a.name)) - Number(!/Google US|Natural|Samantha/i.test(b.name)));
  const select = $("#sel-voice");
  select.replaceChildren();
  select.add(new Option("自动选择英语声音", ""));
  voicesCache.forEach(v => select.add(new Option(v.name + "（" + v.lang + "）", v.voiceURI)));
  select.value = voicesCache.some(v => v.voiceURI === settings.voiceURI) ? settings.voiceURI : "";
}
function setAudioNote(message) {
  const note = $("dialog[open] .audio-note") || $("#screen-" + screen + " .audio-note");
  if (note) note.textContent = message;
}
function speakText(text, {rate = getRate()} = {}) {
  return new Promise(resolve => {
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
      setAudioNote("这个浏览器暂时不能朗读。可以先看句子、自己读；也可以用 Safari、Chrome 或系统浏览器打开。");
      resolve(false); return;
    }
    const token = speakToken;
    let done = false;
    let timeout;
    const finish = ok => {
      if (done) return;
      done = true; clearTimeout(timeout);
      if (pendingSpeech === finish) { pendingSpeech = null; currentUtterance = null; }
      resolve(ok && token === speakToken);
    };
    if (pendingSpeech) pendingSpeech(false);
    pendingSpeech = finish;
    const utterance = new SpeechSynthesisUtterance(text);
    currentUtterance = utterance;
    utterance.lang = "en-US"; utterance.rate = rate;
    const voice = voicesCache.find(v => v.voiceURI === settings.voiceURI) || voicesCache[0];
    if (voice) utterance.voice = voice;
    utterance.onend = () => finish(true);
    utterance.onerror = event => {
      if (token === speakToken && !["canceled", "interrupted"].includes(event.error)) setAudioNote("声音暂时无法播放，请检查音量，或换浏览器再试。您仍可阅读、跟读。");
      finish(false);
    };
    timeout = setTimeout(() => {
      if (token === speakToken) { setAudioNote("声音暂时没有响应，可以再次点朗读，或换浏览器再试。"); try { speechSynthesis.cancel(); } catch {} }
      finish(false);
    }, Math.max(12000, tokenize(text).length * 1800));
    try { speechSynthesis.speak(utterance); } catch { setAudioNote("声音暂时无法播放，请换浏览器再试。"); finish(false); }
  });
}
async function playSequence(texts, button) {
  if (rec) { setAudioNote("请先结束录音，再听示范音。"); return false; }
  stopSpeaking(); setAudioNote("");
  const token = speakToken;
  if (button) button.classList.add("is-speaking");
  let played = true;
  for (const text of texts) {
    if (token !== speakToken || !(await speakText(text))) { played = false; break; }
    await new Promise(resolve => setTimeout(resolve, 280));
  }
  if (button) button.classList.remove("is-speaking");
  return played && token === speakToken;
}
function speakWholePhrase() { return playSequence([getCurrentItem().en], $("#btn-say-phrase")); }
async function speakWordByWord() {
  if (rec) return;
  stopSpeaking(); setAudioNote("");
  const token = speakToken;
  const words = tokenize(getCurrentItem().en);
  const chips = $$("#word-chips .word-chip");
  for (let i=0; i<words.length; i++) {
    if (token !== speakToken) break;
    chips[i].classList.add("is-speaking");
    const ok = await speakText(words[i]);
    chips[i].classList.remove("is-speaking");
    if (!ok) break;
    await new Promise(resolve => setTimeout(resolve, 350));
  }
}
function releaseRecording(session) {
  if (!session) return;
  clearInterval(session.timer); clearTimeout(session.limit);
  if (session.recognition) {
    session.recognition.onresult = null; session.recognition.onerror = null; session.recognition.onend = null;
    try { session.recognition.abort(); } catch {}
  }
  if (session.recorder) {
    session.recorder.ondataavailable = null; session.recorder.onstop = null; session.recorder.onerror = null;
    if (session.recorder.state !== "inactive") { try { session.recorder.stop(); } catch {} }
  }
  if (session.stream) session.stream.getTracks().forEach(track => track.stop());
}
function stopRecSoft() {
  recVersion++;
  releaseRecording(rec); rec = null;
  recordingBlob = null; soundRecordingBlob = null;
}
function showScreen(name) {
  stopSpeaking(); stopRecSoft();
  $$('dialog[open]').forEach(dialog => dialog.close());
  screen = name;
  $$(".screen").forEach(el => el.hidden = el.id !== "screen-" + name);
  $("#btn-home").hidden = name === "home";
  if (name === "home") renderHome();
  if (name === "lesson") renderLesson();
  if (name === "practice") renderPractice();
  if (name === "ppt") renderPpt();
  if (name === "sound") renderSound();
  window.scrollTo({top:0});
  $("#screen-" + name + " h1").focus({preventScroll:true});
}
function renderHome() {
  const count = progress.reviewed.length;
  $("#home-title").textContent = currentLesson.name;
  $("#home-course-label").textContent = currentLesson.title + " · 课后复习";
  $("#btn-start-practice").textContent = count === totalItems && totalItems ? "再复习一遍 →" : progress.started ? "继续上次学习 →" : "开始复习 →";
  $("#home-progress").textContent = totalItems ? progress.started ? "已复习 " + count + "／" + totalItems + " 条 · 接着练第 " + (groupOf(progress.index)+1) + " 组第 " + (progress.index%GROUP_SIZE+1) + " 条" : "共 " + totalItems + " 条 · 分成 " + Math.ceil(totalItems/GROUP_SIZE) + " 组" : "请稍等，正在准备课程。";
  for (const id of ["btn-start-practice","btn-open-ppt","btn-open-practice"]) $("#"+id).disabled = courseLoading || !totalItems;
  $("#practice-menu-note").textContent = currentLesson.itemCount + " 条跟读，想练哪条就选哪条";
  $$(".course-label").forEach(el => el.textContent = currentLesson.title);
  const download = $("#ppt-download"); download.href = currentLesson.download;
  download.textContent = "下载「" + currentLesson.title + "」原版 PPT（" + Math.ceil(currentLesson.downloadBytes/1048576) + " MB）";
  download.hidden = !totalItems || courseLoading;
  $("#ppt-course-download").href = currentLesson.download;
  renderCatalog(); updateStorageNote();
}
function enterPractice(index, {play = true} = {}) {
  if (courseLoading || !totalItems) return;
  currentIndex = index; progress.index = index; progress.started = true; saveProgress();
  showScreen("practice");
  if (play && settings.autoSpeak) speakWholePhrase();
}
function renderLesson() {
  const list = $("#word-list"); list.replaceChildren();
  for (let start=0; start<totalItems; start+=GROUP_SIZE) {
    const section = document.createElement("section"); section.className = "lesson-group";
    const title = document.createElement("h2"); title.textContent = "第 " + (groupOf(start)+1) + " 组 · " + Math.min(GROUP_SIZE,totalItems-start) + " 句";
    section.append(title);
    const ul = document.createElement("ul"); ul.className = "word-list";
    currentLesson.items.slice(start,start+GROUP_SIZE).forEach((item, offset) => {
      const index = start + offset;
      const li = document.createElement("li"); li.className = "word-item";
      const row = document.createElement("button"); row.type = "button"; row.className = "word-main";
      row.innerHTML = '<span class="word-en" lang="en">' + escapeHtml(item.en) + '</span><span class="word-zh">' + escapeHtml(item.zh) + '</span>' + (progress.reviewed.includes(index) ? '<span class="reviewed">✓ 已复习</span>' : '');
      row.setAttribute("aria-label", "练习第 " + (index+1) + " 句 " + item.en);
      row.addEventListener("click", () => enterPractice(index));
      const play = document.createElement("button"); play.type = "button"; play.className = "btn btn-soft"; play.textContent = "🔊 听一听";
      play.setAttribute("aria-label", "朗读 " + item.en); play.addEventListener("click", () => playSequence([item.en],play));
      li.append(row,play); ul.append(li);
    });
    section.append(ul); list.append(section);
  }
}
function renderPractice() {
  const item = getCurrentItem(); const group = groupOf(currentIndex);
  $("#practice-progress").textContent = "第 " + (group+1) + " 组 · 本组第 " + (currentIndex%GROUP_SIZE+1) + "／" + Math.min(GROUP_SIZE,totalItems-group*GROUP_SIZE) + " 句";
  $("#phrase-en").textContent = item.en; $("#phrase-zh").textContent = item.zh;
  $("#phrase-source").textContent = currentLesson.title + " · 原课件第 " + item.sourcePage + " 页" + (item.note ? " · " + item.note : "");
  $("#phrase-hint").textContent = item.hint || ""; $("#hint-details").hidden = !item.hint; $("#hint-details").open = false;
  $(".word-details").open = false; $("#audio-note").textContent = "";
  const chips = $("#word-chips"); chips.replaceChildren();
  tokenize(item.en).forEach(word => {
    const button = document.createElement("button"); button.type = "button"; button.className = "word-chip"; button.textContent = word; button.lang = "en";
    button.setAttribute("aria-label", "听单词 " + word); button.addEventListener("click", () => playSequence([word],button)); chips.append(button);
  });
  $("#btn-prev").disabled = currentIndex === 0;
  $("#btn-next").textContent = (currentIndex+1)%GROUP_SIZE === 0 || currentIndex === totalItems-1 ? "我练过了，完成这一组 →" : "我练过了，下一句 →";
  resetRecordUI();
}
function resetRecordUI() {
  stopRecSoft();
  for (const id of ["record-live","record-processing","record-result"]) $("#"+id).hidden = true;
  $("#record-idle").hidden = false; $("#record-title").textContent = "② 跟着读一遍";
  $("#chk-recognition").checked = settings.recognition;
  setSupportNote();
}
function recordingSupported() { return !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder); }
function recognitionClass() { return window.SpeechRecognition || window.webkitSpeechRecognition; }
function setSupportNote() {
  $("#btn-record").disabled = !recordingSupported();
  $("#chk-recognition").disabled = !recognitionClass();
  const note = $("#support-note");
  note.textContent = !recordingSupported() ? "这个浏览器暂时不能录音。您可以听示范音、自己跟读，然后点下一句。" : !recognitionClass() ? "这个浏览器暂时不能识别文字，但可以录音回放。听读和继续学习不受影响。" : "录音时请允许使用麦克风。电脑可能听错，识别文字仅供参考。";
}
function validSession(session) { return rec === session && session.version === recVersion && session.screen === screen; }
async function startRecording(owner = "practice") {
  if (rec) return;
  const isSound = owner === "sound";
  if (!recordingSupported()) {
    if (isSound) $("#sound-rec-status").textContent = "这个浏览器不能录音，可以听示范音并自己跟读。";
    else setSupportNote();
    return;
  }
  stopSpeaking();
  const session = {version:++recVersion, screen:screen, owner, chunks:[], transcript:"", error:"", stream:null, recorder:null, recognition:null, finishing:false};
  rec = session;
  if (isSound) {
    soundRecordingBlob = null; $("#sound-play-mine").hidden = true; $("#sound-rec-status").textContent = "正在等待麦克风权限…"; $("#sound-rec").textContent = "取消录音";
  } else {
    recordingBlob = null; $("#record-idle").hidden = true; $("#record-result").hidden = true; $("#record-live").hidden = false;
    $("#record-status").textContent = "正在等待麦克风权限，您也可以点结束取消。"; $("#rec-timer").textContent = "";
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({audio:true});
    if (!validSession(session)) { stream.getTracks().forEach(track => track.stop()); return; }
    session.stream = stream;
    session.recorder = new MediaRecorder(stream);
    session.recorder.ondataavailable = event => { if (validSession(session) && event.data.size) session.chunks.push(event.data); };
    session.recorder.onerror = () => { if (validSession(session)) { session.error = "录音暂时失败"; finishRecording(); } };
    session.recorder.start();
    if (!isSound && settings.recognition && recognitionClass()) {
      try {
        const recognition = new (recognitionClass())(); session.recognition = recognition;
        recognition.lang = "en-US"; recognition.continuous = true; recognition.interimResults = false;
        recognition.onresult = event => {
          if (!validSession(session)) return;
          for (let i=event.resultIndex; i<event.results.length; i++) if (event.results[i].isFinal) session.transcript += " " + event.results[i][0].transcript;
        };
        recognition.onerror = event => { if (validSession(session)) session.error = event.error; };
        recognition.start();
      } catch { session.error = "recognition-unavailable"; }
    }
    const limitSeconds = isSound ? 20 : Math.min(90, Math.max(20, 10 + tokenize(getCurrentItem().en).length * 2));
    const deadline = Date.now() + limitSeconds * 1000;
    const update = () => { if (!validSession(session)) return; const seconds = Math.max(0, Math.ceil((deadline-Date.now())/1000)); (isSound ? $("#sound-rec-status") : $("#rec-timer")).textContent = "正在录音，最多还有 " + seconds + " 秒。读完请点结束。"; };
    if (isSound) $("#sound-rec").textContent = "■ 结束录音";
    else $("#record-status").textContent = "正在录音，读完点“结束录音”。";
    update(); session.timer = setInterval(update,1000); session.limit = setTimeout(() => finishRecording(),limitSeconds * 1000);
  } catch (error) {
    if (!validSession(session)) return;
    releaseRecording(session); rec = null;
    const message = error.name === "NotAllowedError" ? "麦克风没有获准使用。可在浏览器的网站权限中允许麦克风后，再点录音。也可以直接跟读、继续学习。" : error.name === "NotFoundError" ? "没有找到麦克风。请检查设备连接；也可以自己跟读、继续学习。" : "暂时不能录音，请检查麦克风是否被其他程序占用。您可以重试，或自己跟读、继续学习。";
    if (isSound) { $("#sound-rec-status").textContent = message; $("#sound-rec").textContent = "🎤 再试一次录音"; }
    else { $("#record-live").hidden = true; $("#record-idle").hidden = false; $("#support-note").textContent = message; }
  }
}
async function finishRecording() {
  const session = rec;
  if (!session || session.finishing) return;
  if (!session.recorder) {
    const owner = session.owner; stopRecSoft();
    if (owner === "sound") { $("#sound-rec-status").textContent = "已取消。您仍可以听示范音、自己跟读。"; $("#sound-rec").textContent = "🎤 录下我读的声音"; }
    else resetRecordUI();
    return;
  }
  session.finishing = true; clearInterval(session.timer); clearTimeout(session.limit);
  if (session.owner === "practice") { $("#record-live").hidden = true; $("#record-processing").hidden = false; }
  else $("#sound-rec-status").textContent = "正在整理录音…";
  if (session.recognition) {
    await new Promise(resolve => {
      let timer = setTimeout(resolve,1200);
      session.recognition.onend = () => { clearTimeout(timer); resolve(); };
      try { session.recognition.stop(); } catch { clearTimeout(timer); resolve(); }
    });
  }
  if (!validSession(session)) return;
  await new Promise(resolve => {
    let timer = setTimeout(resolve,2000);
    session.recorder.onstop = () => { clearTimeout(timer); resolve(); };
    if (session.recorder.state === "inactive") { clearTimeout(timer); resolve(); }
    else { try { session.recorder.stop(); } catch { clearTimeout(timer); resolve(); } }
  });
  if (!validSession(session)) return;
  const blob = session.chunks.length ? new Blob(session.chunks, {type:session.recorder.mimeType || "audio/webm"}) : null;
  releaseRecording(session); rec = null;
  if (session.owner === "sound") {
    soundRecordingBlob = blob;
    $("#sound-play-mine").hidden = !blob?.size;
    $("#sound-rec-status").textContent = blob?.size ? "录好了，可以回放，对照示范音。" : "没有录到声音，可以再试一次，或自己跟读。";
    $("#sound-rec").textContent = "🎤 再录一次";
  } else {
    recordingBlob = blob;
    showFeedback(session.transcript.trim(), session.error);
  }
}
function showFeedback(transcript, error) {
  $("#record-processing").hidden = true; $("#record-result").hidden = false;
  $("#btn-play-mine").hidden = !recordingBlob?.size;
  $("#recognized-text").textContent = transcript || "（这次没有识别出的文字）";
  $("#record-title").textContent = "② 已经试着开口了，真好！";
  const target = tokenize(getCurrentItem().en);
  const heard = tokenize(transcript).map(w => w.toLowerCase());
  const unmatched = target.filter(w => !heard.includes(w.toLowerCase()));
  let message;
  if (!settings.recognition || !recognitionClass()) message = "可以回放自己的声音，与示范音对照。您也可以直接继续下一句。";
  else if (!transcript) message = error === "network" ? "在线识别暂时连不上。可以回放录音、再试一次，或继续学习。" : "电脑这次可能没有听清。可以再听一遍示范音、回放自己的声音，或直接继续。";
  else if (unmatched.length) message = "电脑听到的内容与原句有些不同，可能没有听清。这些词可以再听一次，识别文字不能判断发音是否标准。";
  else message = "电脑听到了这句话。识别文字仅供参考，您可以回放对照，或继续下一句。";
  if (!recordingBlob?.size) message += " 这次没有可回放的录音，可以重试。";
  $("#feedback-msg").textContent = message;
  const list = $("#feedback-words"); list.replaceChildren();
  (transcript ? unmatched : target).forEach(word => {
    const button = document.createElement("button"); button.type = "button"; button.className = "fb-word"; button.textContent = "再听 " + word;
    button.addEventListener("click", () => playSequence([word],button)); list.append(button);
  });
}
function playMyRecording(blob = recordingBlob) {
  if (!blob?.size) return;
  if (rec) return;
  stopSpeaking(); activeAudioURL = URL.createObjectURL(blob);
  const audio = new Audio(activeAudioURL); activeAudio = audio;
  const cleanup = () => { if (activeAudio === audio) { activeAudio = null; URL.revokeObjectURL(activeAudioURL); activeAudioURL = null; } };
  audio.onended = cleanup; audio.onerror = () => { setAudioNote("录音暂时无法播放，可以再录一次。"); cleanup(); };
  audio.play().catch(() => { setAudioNote("录音暂时无法播放，请检查设备音量或再录一次。"); cleanup(); });
}
function goNext() {
  if (screen !== "practice" || $("#dialog-done").open) return;
  if (!progress.reviewed.includes(currentIndex)) progress.reviewed.push(currentIndex);
  const atBoundary = (currentIndex+1)%GROUP_SIZE === 0 || currentIndex === totalItems-1;
  if (atBoundary) {
    completedGroup = groupOf(currentIndex);
    progress.index = currentIndex+1 < totalItems ? currentIndex+1 : 0; saveProgress();
    stopSpeaking(); stopRecSoft();
    const start = completedGroup*GROUP_SIZE;
    const count = progress.reviewed.filter(i => i >= start && i < start+GROUP_SIZE).length;
    $("#done-heading").textContent = "第 " + (completedGroup+1) + " 组复习告一段落！";
    $("#done-body").innerHTML = '<p class="done-meta">这一组已复习 ' + count + '／' + Math.min(GROUP_SIZE,totalItems-start) + ' 条</p><p>' + escapeHtml(currentLesson.title) + '累计复习 ' + progress.reviewed.length + '／' + totalItems + ' 条，重复练习只计一次。</p><p>休息一下也很好，下次可以接着学。</p>';
    $("#btn-done-continue").hidden = currentIndex === totalItems-1;
    $("#btn-done-again").textContent = "再练这一组";
    $("#dialog-done").showModal();
  } else enterPractice(currentIndex+1);
}
function updateSettingsUI() {
  document.documentElement.style.fontSize = (20*Number(settings.fontScale)) + "px";
  $("#sel-fontsize").value = settings.fontScale; $("#sel-speed").value = settings.speed;
  $("#chk-autospeak").checked = settings.autoSpeak;
}
function openDialog(id) { stopSpeaking(); $("#"+id).showModal(); }
function bindEvents() {
  $(".brand").addEventListener("click", event => {event.preventDefault(); returnHome();});
  $("#btn-home").addEventListener("click", returnHome);
  $("#btn-open-settings").addEventListener("click", () => {refreshVoices(); openDialog("dialog-settings");});
  $("#btn-help").addEventListener("click", () => openDialog("dialog-help"));
  $$(".close-dialog").forEach(button => button.addEventListener("click", () => button.closest("dialog").close()));
  $$("dialog").forEach(dialog => dialog.addEventListener("close", stopSpeaking));
  $("#dialog-done").addEventListener("cancel", event => {event.preventDefault(); returnHome();});
  $("#btn-start-practice").addEventListener("click", () => enterPractice(progress.index));
  $("#btn-open-practice").addEventListener("click", () => showScreen("lesson"));
  $("#btn-back-lesson").addEventListener("click", () => showScreen("lesson"));
  $("#btn-play-all").addEventListener("click", () => playSequence(currentLesson.items.map(item => item.en),$("#btn-play-all")));
  $("#btn-say-phrase").addEventListener("click", speakWholePhrase);
  $("#btn-say-words").addEventListener("click", speakWordByWord);
  $$(".stop-audio").forEach(button => button.addEventListener("click", stopSpeaking));
  $("#btn-record").addEventListener("click", () => startRecording());
  $("#btn-stop").addEventListener("click", finishRecording);
  $("#btn-retry").addEventListener("click", () => {resetRecordUI(); startRecording();});
  $("#btn-play-mine").addEventListener("click", () => playMyRecording());
  $("#btn-next").addEventListener("click", goNext);
  $("#btn-prev").addEventListener("click", () => {if(currentIndex>0) enterPractice(currentIndex-1);});
  $("#btn-close-done").addEventListener("click", () => showScreen("home"));
  $("#btn-done-rest").addEventListener("click", () => showScreen("home"));
  $("#btn-done-continue").addEventListener("click", () => enterPractice(progress.index));
  $("#btn-done-again").addEventListener("click", () => enterPractice(completedGroup*GROUP_SIZE));
  $("#sel-fontsize").addEventListener("change", event => {settings.fontScale=event.target.value;saveSettings();updateSettingsUI();});
  $("#sel-speed").addEventListener("change", event => {settings.speed=event.target.value;saveSettings();});
  $("#sel-voice").addEventListener("change", event => {settings.voiceURI=event.target.value;saveSettings();});
  $("#chk-autospeak").addEventListener("change", event => {settings.autoSpeak=event.target.checked;saveSettings();});
  $("#chk-recognition").addEventListener("change", event => {settings.recognition=event.target.checked;saveSettings();});
  $("#btn-test-voice").addEventListener("click", () => playSequence(["Hello! Nice to meet you."],$("#btn-test-voice")));
}
function init() {
  bindEvents(); bindCourseEvents(); bindSoundEvents(); updateSettingsUI(); refreshVoices();
  if(window.speechSynthesis) speechSynthesis.addEventListener("voiceschanged", refreshVoices);
  $("#wechat-guide").hidden = !/MicroMessenger/i.test(navigator.userAgent);
  showScreen("home");
  selectCourse(courseProgress.lastCourseId);
  window.addEventListener("pagehide", () => {stopSpeaking();stopRecSoft();});
  document.addEventListener("visibilitychange", () => {if(document.hidden) {stopSpeaking();if(rec) {const owner=rec.owner;stopRecSoft();if(owner==="practice")resetRecordUI();else {$("#sound-rec").textContent="🎤 录下我读的声音";$("#sound-rec-status").textContent="已停止录音，可以重新录。";}}}});
}
document.addEventListener("DOMContentLoaded", init);
