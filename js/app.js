/* Independent local learning records; five items per group, optional recording. */
"use strict";
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
const escapeHtml = text => String(text).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const tokenize = text => text.match(/[A-Za-z]+(?:['’‘-][A-Za-z]+)*|\d+(?::\d+)?(?:[-–]\d+)?/g) || [];
const GROUP_SIZE = 5;
const DEFAULT_SETTINGS = {speed:"0.8", fontScale:"1", volume:100, autoSpeak:true, hint:false, voiceURI:"", recognition:true, audioSource:"qwen", analysisMode:"azure"};
let storageAvailable = true;
function readStored(key) {
  try { return JSON.parse(localStorage.getItem(key) || "null"); }
  catch { storageAvailable = false; return null; }
}
const oldSettings = readStored("yl-en-settings") || {};
const settings = {...DEFAULT_SETTINGS};
if (oldSettings.volume !== undefined) settings.volume = AudioOutput.clamp(oldSettings.volume);
AudioOutput.setVolume(settings.volume);
for (const key of ["speed", "fontScale"]) {
  const allowed = key === "speed" ? ["0.65","0.8","0.95"] : ["1","1.14","1.28"];
  if (allowed.includes(String(oldSettings[key]))) settings[key] = String(oldSettings[key]);
}
for (const key of ["autoSpeak", "recognition"]) if (typeof oldSettings[key] === "boolean") settings[key] = oldSettings[key];
if (typeof oldSettings.voiceURI === "string") settings.voiceURI = oldSettings.voiceURI;
if (["qwen","browser"].includes(oldSettings.audioSource)) settings.audioSource=oldSettings.audioSource;
if (["azure","browser"].includes(oldSettings.analysisMode)) settings.analysisMode=oldSettings.analysisMode;
if (!SpeechServices.local) settings.analysisMode="browser";
const legacyProgress = readStored("yl-en-progress-v1");
const savedCourses = readStored("yl-en-progress-v2");
const courseProgress = {version:2, lastCourseId:legacyProgress?.lessonId==="greet1"?"greet1":(LESSONS.find(l=>l.level==="beginner")?.id||"greet1"), courses:{}};
courseProgress.lastCourseByLevel = {};
if (savedCourses?.version === 2 && savedCourses.courses && typeof savedCourses.courses === "object") {
  for (const lesson of LESSONS) if (savedCourses.courses[lesson.id]) courseProgress.courses[lesson.id] = savedCourses.courses[lesson.id];
  if (LESSONS.some(l => l.id === savedCourses.lastCourseId)) courseProgress.lastCourseId = savedCourses.lastCourseId;
  for (const level of ["beginner","intermediate"]) {
    const id = savedCourses.lastCourseByLevel?.[level];
    if (LESSONS.some(l => l.id === id && (l.level || "intermediate") === level)) courseProgress.lastCourseByLevel[level] = id;
  }
}
if (!courseProgress.courses.greet1 && legacyProgress?.lessonId === "greet1") courseProgress.courses.greet1 = legacyProgress;
let currentLesson = {...LESSONS[0], items:[], slides:[]};
let totalItems = 0;
let progress = {index:0, reviewed:[], started:false, pptIndex:0};
let currentIndex = 0;
let courseLoadToken = 0;
let courseLoading = false;
let selectedLevel = null;
const courseCache = new Map();
function normalizeProgress(lesson) {
  const old = {...(courseProgress.courses[lesson.id] || {})};
  const migration = lesson.progressMigrations?.find(m => m.from.includes(old.contentVersion ?? null));
  if (migration) {
    const mapped = i => Number.isInteger(i) ? migration.indexMap[i] : null;
    old.reviewed = Array.isArray(old.reviewed) ? old.reviewed.map(mapped) : [];
    const index = mapped(old.index);
    old.index = Number.isInteger(index) ? index : Math.min(Math.max(0, old.index || 0), Math.max(0, lesson.items.length - 1));
  }
  return {lessonId:lesson.id,
    contentVersion:lesson.contentVersion || "2026-11-03",
    index:Number.isInteger(old.index) && old.index >= 0 && old.index < lesson.items.length ? old.index : 0,
    reviewed:Array.isArray(old.reviewed) ? [...new Set(old.reviewed.filter(i => Number.isInteger(i) && i >= 0 && i < lesson.items.length))] : [],
    started:old.started === true,
    pptIndex:Number.isInteger(old.pptIndex) && old.pptIndex >= 0 && old.pptIndex < lesson.slides.length ? old.pptIndex : 0};
}
async function selectCourse(id) {
  const meta = LESSONS.find(l => l.id === id);
  if (!meta) return;
  selectedLevel = meta.level || "intermediate";
  stopSpeaking(); stopRecSoft();
  const token = ++courseLoadToken;
  currentLesson = {...meta, items:[], slides:[]}; totalItems = 0;
  progress = {index:0, reviewed:[], started:false, pptIndex:0};
  courseLoading = true; showScreen("home");
  $("#course-status").textContent = "正在打开「" + meta.title + "」…";
  try {
    let lesson = courseCache.get(id);
    if (!lesson) {
      const response = await fetch(meta.data + "?v=20261116-class-volume3");
      if (!response.ok) throw new Error("course load failed");
      lesson = await response.json();
      if (lesson.id !== id || lesson.items.length !== meta.itemCount || lesson.slides.length !== meta.pageCount) throw new Error("invalid course");
      courseCache.set(id, lesson);
    }
    if (token !== courseLoadToken) return;
    currentLesson = lesson; totalItems = lesson.items.length;
    void SpeechServices.loadCourse(id);
    progress = normalizeProgress(lesson); currentIndex = progress.index;
    courseProgress.lastCourseId = id; courseProgress.lastCourseByLevel[selectedLevel] = id; courseLoading = false; saveProgress();
    $("#course-status").textContent = "";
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
function chooseClass() {
  ++courseLoadToken; courseLoading = false; selectedLevel = null;
  showScreen("classes");
}
function openClass(level) {
  if (!["beginner","intermediate"].includes(level)) return;
  ++courseLoadToken; courseLoading = false; selectedLevel = level;
  showScreen("catalog");
}
function showCatalog() {
  ++courseLoadToken; courseLoading = false;
  if (!selectedLevel) { chooseClass(); return; }
  showScreen("catalog");
}
function renderCatalog() {
  const catalog = $("#course-catalog"); catalog.replaceChildren();
  $("#catalog-title").textContent = selectedLevel === "beginner" ? "初级班课程" : "中级班课程";
  for(const term of ["2026-fall","archive"]) {
    const level = selectedLevel;
    const courses = LESSONS.filter(l => (l.level || "intermediate") === level && (term === "archive" ? l.term !== "2026-fall" : l.term === term));
    if (!courses.length) continue;
    const group=document.createElement("section");group.className="catalog-level";
    const title=document.createElement("h2");title.textContent=term === "archive" ? "往期课程 · 夏季班" : "秋季课程";group.append(title);
    const grid=document.createElement("div");grid.className="course-catalog";grid.setAttribute("aria-label",level==="beginner"?"初级班课程":"中级班课程");group.append(grid);catalog.append(group);
    for (const meta of courses) {
    const button = document.createElement("button"); button.type = "button";
    button.className = "course-choice"; button.dataset.course = meta.id;
    button.setAttribute("aria-pressed", String(meta.id === currentLesson.id));
    const record = courseProgress.courses[meta.id];
    button.innerHTML = '<b>' + escapeHtml(meta.title) + '</b><span>' + meta.pageCount + ' 页课件 · ' + meta.itemCount + ' 条跟读</span><small>' + (record?.started ? '已复习 ' + new Set(Array.isArray(record.reviewed) ? record.reviewed.filter(i => Number.isInteger(i) && i>=0 && i<meta.itemCount) : []).size + ' 条' : '从这里开始') + '</small>';
    button.addEventListener("click", () => selectCourse(meta.id)); grid.append(button);
    }
  }
}
let screen = "classes";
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
function courseDisplayTitle() {return (LESSONS.find(l=>l.id===currentLesson.id)?.level==="beginner"?"初级班 · ":"中级班 · ")+currentLesson.title;}
function teachingInput(item) {
  const text=item.readEn??item.en??"";
  return item.speechKey?{text,speechKey:item.speechKey,letterName:item.kind==="letter"}:text;
}
function practiceWords(item) {
  if(item.kind==="letter") return [teachingInput(item)];
  // Time abbreviations are letter names; A here must not use the article audio.
  return (item.readEn??item.en).split(/(\b[ap]\.\s*m\.)/i).flatMap(part=>{
    if(/^[ap]\.\s*m\.$/i.test(part)) return [part[0],"m"].map(letter=>({text:letter.toUpperCase(),speechKey:"letter-name:"+letter.toLowerCase(),letterName:true}));
    return tokenize(part).map(word=>{const override=currentLesson.wordOverrides?.[word.toLowerCase()];return override?{text:word,speechKey:override.speechKey}:word;});
  });
}
function letterPractice(){return screen==="practice"&&getCurrentItem()?.kind==="letter";}
function groupOf(index) { return Math.floor(index / GROUP_SIZE); }

/* 取消时主动结束等待，确保整课／逐词播放不会在后台继续。 */
function setPracticePlayback(playing) {
  $("#btn-say-phrase").dataset.playing = String(playing);
}
function stopSpeaking() {
  setPracticePlayback(false);
  speakToken++;
  if (pendingSpeech) pendingSpeech(false);
  pendingSpeech = null;
  currentUtterance = null;
  if (window.speechSynthesis) { try { window.speechSynthesis.cancel(); } catch {} }
  if (activeAudio) { activeAudio.pause(); AudioOutput.release(activeAudio); activeAudio = null; }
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
async function speakText(input, {rate = getRate()} = {}) {
  const text=typeof input==="string"?input:input.text;
  const speechKey=typeof input==="string"?null:input.speechKey;
  if(settings.audioSource === "qwen") {
    const token=speakToken;
    const clip=await SpeechServices.clip(text,currentLesson.id,speechKey);
    if(token!==speakToken)return false;
    if(clip) {
      if(clip.reviewNote)setAudioNote(clip.reviewNote);
      const ok=await playTeachingAudio(clip,rate,token);
      if(ok||token!==speakToken)return ok;
    }
    setAudioNote("这段千问声音暂时不可用，已尝试改用浏览器示范音。您仍可继续学习。");
  }
  return speakBrowserText(typeof input!=="string"&&input.letterName?"The letter "+text:text,{rate});
}
function playTeachingAudio(clip,rate,token) {
  return new Promise(resolve=>{
    const audio=new Audio();activeAudio=audio;
    let settled=false;let timer;
    const finish=ok=>{
      if(settled)return;settled=true;clearTimeout(timer);
      audio.onended=null;audio.onerror=null;audio.oncanplay=null;audio.onloadedmetadata=null;
      audio.pause();audio.removeAttribute("src");audio.load();
      AudioOutput.release(audio);
      if(activeAudio===audio)activeAudio=null;
      if(pendingSpeech===finish)pendingSpeech=null;
      if(ok && token===speakToken && screen!=="practice") setAudioNote("已播放千问示范音 · 美式英语女教师。"+(clip.reviewNote?" "+clip.reviewNote:""));
      resolve(ok&&token===speakToken);
    };
    pendingSpeech=finish;audio.preload="auto";
    const enhanced = AudioOutput.prepare(audio);
    updateVolumeUI();
    if (!enhanced && settings.volume > 100) setAudioNote(AudioOutput.description());
    audio.playbackRate=rate;audio.preservesPitch=true;
    audio.onended=()=>finish(true);audio.onerror=()=>finish(false);
    timer=setTimeout(()=>finish(false),Math.max(12000,(clip.duration/rate+10)*1000));
    audio.src=clip.src+(clip.sha256?(clip.src.includes("?")?"&":"?")+"v="+encodeURIComponent(clip.sha256):"");
    audio.play().catch(()=>finish(false));
  });
}
function speakBrowserText(text, {rate = getRate()} = {}) {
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
    utterance.volume = Math.min(1, settings.volume / 100);
    if (settings.volume > 100) setAudioNote(AudioOutput.description(true));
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
  AudioOutput.unlock();
  const token = speakToken;
  if (screen === "practice") setPracticePlayback(true);
  if (button) button.classList.add("is-speaking");
  let played = true;
  for (const text of texts) {
    if (token !== speakToken || !(await speakText(text))) { played = false; break; }
    await new Promise(resolve => setTimeout(resolve, 280));
  }
  if (token === speakToken) {
    if (button) button.classList.remove("is-speaking");
    if (screen === "practice") setPracticePlayback(false);
  }
  return played && token === speakToken;
}
function speakWholePhrase() { return playSequence([teachingInput(getCurrentItem())], $("#btn-say-phrase")); }
async function speakWordByWord() {
  if (rec) return;
  stopSpeaking(); setAudioNote("");
  AudioOutput.unlock();
  const token = speakToken;
  const words = practiceWords(getCurrentItem());
  const chips = $$("#word-chips .word-chip");
  setPracticePlayback(true);
  for (let i=0; i<words.length; i++) {
    if (token !== speakToken) break;
    chips[i].classList.add("is-speaking");
    const ok = await speakText(words[i]);
    if (token !== speakToken) return;
    chips[i].classList.remove("is-speaking");
    if (!ok) break;
    await new Promise(resolve => setTimeout(resolve, 350));
  }
  if (token === speakToken) setPracticePlayback(false);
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
  if(rec?.assessmentController) {rec.assessmentController.abort();SpeechServices.cancel(rec.requestId);}
  if(rec?.assessmentTimeout)clearTimeout(rec.assessmentTimeout);
  releaseRecording(rec); rec = null;
  recordingBlob = null; soundRecordingBlob = null;
}
function showScreen(name) {
  stopSpeaking(); stopRecSoft();
  $$('dialog[open]').forEach(dialog => dialog.close());
  screen = name;
  $$(".screen").forEach(el => el.hidden = el.id !== "screen-" + name);
  const study = name === "home" || name === "practice";
  $("body").dataset.study = String(study);
  $("#btn-home").hidden = ["classes","catalog","practice"].includes(name);
  $("#btn-home span").textContent = study ? "选课程" : "选择课程";
  $("#btn-back-lesson").hidden = name !== "practice";
  $("#btn-change-class").hidden = study || name === "classes";
  $("#btn-help").hidden = study;
  $(".study-footer").hidden = !study;
  $("#study-home").hidden = name !== "practice";
  if (name === "catalog") renderCatalog();
  if (name === "home") renderHome();
  if (name === "lesson") renderLesson();
  if (name === "practice") renderPractice();
  if (name === "ppt") renderPpt();
  if (name === "sound") renderSound();
  window.scrollTo({top:0,behavior:"instant"});
  $("#screen-" + name + " h1").focus({preventScroll:true});
}
function renderHome() {
  const count = progress.reviewed.length;
  $("#home-title").textContent = currentLesson.name;
  const level = currentLesson.level === "beginner" ? "初级班" : "中级班";
  const archive = currentLesson.term === "2026-summer" ? " · 往期" : "";
  $("#home-course-label").textContent = level + archive + "　/　第 " + currentLesson.number + " 课";
  $("#home-title-en").textContent = currentLesson.titleEn || "";
  const done = totalItems > 0 && count === totalItems;
  $("#btn-start-practice span").textContent = done ? "再复习一遍" : progress.started ? "继续学习" : "开始复习";
  const group = groupOf(progress.index) + 1;
  const position = progress.index % GROUP_SIZE + 1;
  $("#home-progress").textContent = !totalItems ? "" : done ? "本课已全部复习" : progress.started
    ? "上次学到第 " + group + " 组，第 " + position + " 句"
    : "每组最多 5 句，共 " + Math.ceil(totalItems/GROUP_SIZE) + " 组";
  $(".progress-note").hidden = !totalItems;
  $("#review-count").textContent = progress.started ? "已复习 " + count + " / " + totalItems + " 条" : "";
  for (const id of ["btn-start-practice","btn-open-ppt","btn-open-practice","btn-open-sound"]) $("#"+id).disabled = courseLoading || !totalItems;
  $("#ppt-menu-note").textContent = currentLesson.pageCount + " 页";
  $("#practice-menu-note").textContent = currentLesson.itemCount + " 句";
  $$(".course-label").forEach(el => el.textContent = courseDisplayTitle());
  const download = $("#ppt-download"); download.href = currentLesson.download;
  download.title = "下载「" + currentLesson.title + "」原版 PPT（" + Math.ceil(currentLesson.downloadBytes/1048576) + " MB）";
  download.hidden = !totalItems || courseLoading;
  $("#ppt-course-download").href = currentLesson.download;
  updateStorageNote();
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
      play.setAttribute("aria-label", "朗读 " + item.en); play.addEventListener("click", () => playSequence([teachingInput(item)],play));
      li.append(row,play); ul.append(li);
    });
    section.append(ul); list.append(section);
  }
}
function renderPractice() {
  const item = getCurrentItem(); const group = groupOf(currentIndex);
  const size = Math.min(GROUP_SIZE,totalItems-group*GROUP_SIZE);
  const position = currentIndex % GROUP_SIZE + 1;
  $("#practice-title").textContent = currentLesson.name;
  $("#practice-progress").textContent = "第 " + (group+1) + " 组 · 第 " + position + " / " + size + " 句";
  const steps = $("#practice-steps");
  steps.replaceChildren();
  for (let i=0; i<size; i++) {
    const segment = document.createElement("span");
    if (i < position) segment.className = "filled";
    steps.append(segment);
  }
  $("#phrase-en").textContent = item.en; $("#phrase-zh").textContent = item.zh;
  $("#phrase-source").textContent = courseDisplayTitle() + " · 原课件第 " + item.sourcePage + " 页";
  $("#phrase-note").textContent = [item.speaker,item.note].filter(Boolean).join(" · ");
  $("#phrase-note").hidden = !item.speaker && !item.note;
  $("#record-settings").open = false;
  $("#phrase-hint").textContent = item.hint || ""; $("#hint-details").hidden = !item.hint; $("#hint-details").open = false;
  $(".word-details").open = false; $("#audio-note").textContent = "";
  const chips = $("#word-chips"); chips.replaceChildren();
  practiceWords(item).forEach(word => {
    const wordLabel=typeof word==="string"?word:word.text;
    const button = document.createElement("button"); button.type = "button"; button.className = "word-chip"; button.textContent = wordLabel; button.lang = "en";
    button.setAttribute("aria-label", (item.kind==="letter"?"听字母 ":"听单词 ") + wordLabel); button.addEventListener("click", () => playSequence([word],button)); chips.append(button);
  });
  $("#btn-prev").disabled = currentIndex === 0;
  $("#btn-next span").textContent = position === size ? "完成本组" : "下一句";
  resetRecordUI();
}
function resetRecordUI() {
  $("#btn-cancel-assessment").disabled=true;
  $("#assessment-details").hidden=true;$("#assessment-details").replaceChildren();
  $("#assessment-test-note").hidden=true;
  stopRecSoft();
  for (const id of ["record-live","record-processing","record-result"]) $("#"+id).hidden = true;
  $("#record-idle").hidden = false;
  $("#record-processing p").textContent = "正在整理录音，请稍等…";
  $("#chk-recognition").checked = settings.recognition;
  setSupportNote();
}
function recordingSupported() { return !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder); }
function recognitionClass() { return window.SpeechRecognition || window.webkitSpeechRecognition; }
function setSupportNote() {
  $("#btn-record").disabled = !recordingSupported();
  $("#chk-recognition").disabled = settings.analysisMode === "browser" && !recognitionClass();
  $("#sel-analysis-mode").value=settings.analysisMode;
  $("#sel-analysis-mode").disabled=letterPractice();
  $("#recognized-text").hidden=letterPractice();$(".recognized-label").hidden=letterPractice();
  if(letterPractice()) {
    $("#chk-recognition").disabled=true;$("#chk-recognition").checked=false;
    $("#assessment-status").textContent="字母名称跟读：先听字母的名称，再自己读。此条只录音回放，不进行发音评测。";
    $("#record-privacy").textContent="此条录音只供本次回放，不发送至评测服务。";
    $("#support-note").textContent=recordingSupported()?"字母名称只录音回放，不评测。":"这个浏览器不能录音，仍可听示范音、自己跟读和继续学习。";
    return;
  }
  const status=$("#assessment-status");
  status.textContent=settings.analysisMode === "azure" ? SpeechServices.health.assessment?.ready ? "英语发音评测已就绪 · 仅美式英语 · 录音将发送至 Azure。" : "发音评测尚未配置。您仍可听示范音、录音回放和继续学习。" : "当前仅使用浏览器文字识别，不能据此判断发音。";
  $("#record-privacy").textContent=settings.analysisMode === "azure" ? "仅在开启录音分析且本机服务配置就绪后，录音才会发送至 Azure 进行英语发音评测。本机不持久保存录音；关闭后只录音回放。" : "开启录音分析时，浏览器可能使用其提供方的在线文字识别服务。识别文字不能判断发音；本站不持久保存录音。";
  const note = $("#support-note");
  note.textContent = !recordingSupported() ? "这个浏览器暂时不能录音。您可以听示范音、自己跟读，然后点下一句。" : settings.analysisMode === "browser" && !recognitionClass() ? "这个浏览器暂时不能识别文字，但可以录音回放。听读和继续学习不受影响。" : "不录音也可以继续";
  if (recordingSupported() && settings.recognition) {
    if (settings.analysisMode === "browser" && recognitionClass()) note.textContent = "录音可选，浏览器可能在线识别文字";
    if (settings.analysisMode === "azure" && SpeechServices.health.assessment?.ready) note.textContent = "录音可选，录音将发送至 Azure 评测";
  }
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
  const session = {version:++recVersion, screen:screen, owner, chunks:[], transcript:"", error:"", stream:null, recorder:null, recognition:null, finishing:false,
    courseId:currentLesson.id,itemIndex:currentIndex,mode:settings.analysisMode,analyze:settings.recognition,requestId:typeof crypto.randomUUID==="function"?crypto.randomUUID():"rec_"+Date.now()+"_"+recVersion};
  if(isSound && $("#sound-enable-assessment").checked) {
    session.courseId="sound";session.itemIndex=Number($("#sound-assessment-word").value);session.mode="azure";session.analyze=true;
    session.reference=soundAssessmentWords()[session.itemIndex];
  }
  if(!isSound && letterPractice())session.analyze=false;
  rec = session;
  if (isSound) {
    $("#sound-record-result").hidden=true;$("#sound-cancel-assessment").hidden=true;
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
    if (!isSound && session.analyze && session.mode === "browser" && recognitionClass()) {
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
  releaseRecording(session);
  if (session.owner === "sound") {
    rec=null;
    soundRecordingBlob = blob;
    $("#sound-play-mine").hidden = !blob?.size;
    $("#sound-rec-status").textContent = blob?.size ? "录好了，可以回放，对照示范音。" : "没有录到声音，可以再试一次，或自己跟读。";
    $("#sound-rec").textContent = "🎤 再录一次";
    if(session.courseId==="sound" && blob?.size) {rec=session;await assessSoundRecording(session,blob);}
  } else {
    recordingBlob = blob;
    if(session.mode === "azure" && session.analyze && blob?.size) {
      if(!SpeechServices.health.assessment?.ready) {
        rec=null;showFeedback("","assessment_not_configured");return;
      }
      session.assessmentController=new AbortController();
      $("#btn-cancel-assessment").disabled=false;
      session.assessmentTimeout=setTimeout(()=>{session.assessmentController.abort();SpeechServices.cancel(session.requestId);},165000);
      $("#record-processing p").textContent="正在评测英语发音，您也可以直接继续下一句。";
      try {
        const result=await SpeechServices.assess(blob,session,session.assessmentController.signal);
        if(!validSession(session))return;
        showAssessmentFeedback(result);
      } catch(error) {
        if(!validSession(session))return;
        showFeedback("","assessment_failed");
        $("#feedback-msg").textContent=error.name==="AbortError"?"本次评测等待较久，已停止等待。可以回放录音、重试或继续学习。":error.message;
      } finally {clearTimeout(session.assessmentTimeout);if(validSession(session))rec=null;}
    } else {
      rec=null;showFeedback(session.transcript.trim(),session.analyze?session.error:"record_only");
    }
  }
}
function showFeedback(transcript, error) {
  $("#assessment-details").hidden=true;$("#assessment-details").replaceChildren();$("#assessment-test-note").hidden=true;
  $("#record-processing").hidden = true; $("#record-result").hidden = false;
  $("#btn-play-mine").hidden = !recordingBlob?.size;
  $("#recognized-text").textContent = transcript || "（这次没有识别出的文字）";
  $("#record-title").textContent = recordingBlob?.size ? "听听自己读的" : "再试一次";
  const target = tokenize(getCurrentItem().en);
  const diff = EnglishFeedback.align(getCurrentItem().en,transcript);
  const unmatched = [...new Set(diff.changes.filter(x=>x.expected).map(x=>x.expected))];
  let message;
  if(error === "assessment_cancelled") message="已取消本次评测等待，录音仍可回放。没有生成新的发音结论；已发送的录音仍可能产生服务用量。";
  else if(error === "assessment_not_configured") message="发音评测尚未配置，本次没有上传录音，也没有生成发音结论。可以回放、听示范音，或继续学习。";
  else if(error === "assessment_failed") message="本次未得到可用的发音结果。可以回放录音、重试或继续学习。";
  else if(error === "record_only" || !settings.recognition || (settings.analysisMode === "browser" && !recognitionClass())) message = "可以回放自己的声音，与示范音对照。您也可以直接继续下一句。";
  else if (!transcript) message = error === "network" ? "在线识别暂时连不上。可以回放录音、再试一次，或继续学习。" : "电脑这次可能没有听清。可以再听一遍示范音、回放自己的声音，或直接继续。";
  else if (diff.changes.length) message = diff.reordered ? "电脑听到的词序与原句不同，可能没有听清。可以再听原句，识别文字不能判断发音。" : "电脑听到的词句与原句有些不同，可能没有听清。可以对照原句再听一次，识别文字不能判断发音。";
  else message = "电脑听到了这句话。识别文字仅供参考，您可以回放对照，或继续下一句。";
  if (!recordingBlob?.size) message += " 这次没有可回放的录音，可以重试。";
  $("#feedback-msg").textContent = message;
  const list = $("#feedback-words"); list.replaceChildren();
  if(letterPractice()) {
    const button=document.createElement("button");button.type="button";button.className="btn btn-soft";button.textContent="再听字母 "+getCurrentItem().readEn;
    button.addEventListener("click",()=>playSequence([teachingInput(getCurrentItem())],button));list.append(button);return;
  }
  (transcript ? unmatched : target).slice(0,2).forEach(word => {
    const button = document.createElement("button"); button.type = "button"; button.className = "fb-word"; button.textContent = "再听 " + word;
    button.addEventListener("click", () => playSequence([word],button)); list.append(button);
  });
}
function showAssessmentFeedback(result,reference=getCurrentItem().en,owner="practice") {
  const $=selector=>document.querySelector(owner==="sound"?"#sound-"+selector.slice(1):selector);
  if(owner==="sound") {$("#record-result").hidden=false;$("#recognized-text").textContent=result.transcript||"（这次没有识别出的文字）";}
  else showFeedback(result.transcript,"");
  const {suggestions,diff}=EnglishFeedback.suggestions(result,reference);
  $("#feedback-msg").textContent=suggestions.length ? "建议再练的地方：下面是本次评测发现的疑点，可能受录音条件影响。先听示范，再慢慢试一次。" : "本次评测未返回明确的发音疑点。您仍可回放对照，或继续下一句。";
  $("#assessment-test-note").hidden=!result.isTestFixture;
  const list=$("#feedback-words");list.replaceChildren();
  for(const suggestion of suggestions) {
    const card=document.createElement("div");card.className="feedback-suggestion";
    const description=document.createElement("p");
    if(suggestion.kind==="sound") {const phones=(suggestion.phones||[]).filter(p=>typeof p.accuracy==="number"&&p.accuracy<60).map(p=>"/"+p.phoneme+"/").join("、");description.textContent="“"+suggestion.word+"”："+(phones?phones+" 这些音":"这个词的声音")+"可以再听一次。";}
    else description.textContent=suggestion.type==="missing"?"文字对照：电脑可能没听到 “"+suggestion.expected+"”。":suggestion.type==="extra"?"文字对照：电脑另外听到了 “"+suggestion.heard+"”。":"文字对照：原句是 “"+suggestion.expected+"”，电脑听成了 “"+suggestion.heard+"”。";
    card.append(description);
    if(suggestion.kind==="sound"||suggestion.expected) {
      const button=document.createElement("button");button.type="button";button.className="btn btn-soft";button.textContent="听这个词 · "+suggestion.word;
      button.addEventListener("click",()=>playSequence([suggestion.word],button));card.append(button);
    }
    list.append(card);
  }
  const original=document.createElement("button");original.type="button";original.className="btn btn-soft";original.textContent="再听原句";original.addEventListener("click",()=>playSequence([reference],original));list.append(original);
  const details=$("#assessment-details");details.replaceChildren();details.hidden=false;
  const summary=document.createElement("summary");summary.textContent="展开查看单词与音素参考（IPA）";details.append(summary);
  const explanation=document.createElement("p");explanation.textContent="音素来自 Azure 的声音分析；文字对照用于检查漏词、多读和词序。两者不是同一种判断。候选音不一定就是实际读音。";details.append(explanation);
  if(diff.reordered){const p=document.createElement("p");p.textContent="文字对照提示：本次识别到的词序可能与原句不同。";details.append(p);}
  for(const word of result.words||[]) {
    const row=document.createElement("p");row.className="phoneme-row";
    const label=document.createElement("b");label.textContent=word.word+" ";row.append(label);
    const phones=word.phonemes||[];
    const text=phones.map(p=>"/"+p.phoneme+"/"+(typeof p.accuracy==="number"&&p.accuracy<60?"（可再听一次）":"")+(p.alternatives?.length?"（候选 "+p.alternatives.map(a=>"/"+a.phoneme+"/").join("、")+"）":"")).join(" · ");
    row.append(document.createTextNode(text||"本次未返回音素细节"));details.append(row);
  }
  const metrics=document.createElement("p");metrics.className="source-note";metrics.textContent="美式英语 · "+(result.metrics?.fluency!=null?"已返回流利度参考":"未返回流利度参考")+" · "+(result.metrics?.completenessSource==="local-word-alignment"?"完整度参考来自本机词句对齐，不是声音准确率":result.metrics?.completeness!=null?"已返回完整度参考":"完整度请结合原句与识别文字查看")+"。未开启重音、语调与韵律评测。";details.append(metrics);
}
function cancelAssessmentKeepRecording() {
  if(!rec?.assessmentController)return;
  const blob=recordingBlob;stopRecSoft();recordingBlob=blob;
  showFeedback("","assessment_cancelled");
}
function playMyRecording(blob = recordingBlob) {
  if (!blob?.size) return;
  if (rec) return;
  stopSpeaking(); activeAudioURL = URL.createObjectURL(blob);
  const audio = new Audio(activeAudioURL); activeAudio = audio;
  AudioOutput.prepare(audio);
  const cleanup = () => { AudioOutput.release(audio); if (activeAudio === audio) { activeAudio = null; URL.revokeObjectURL(activeAudioURL); activeAudioURL = null; } };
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
  $("#practice-rate").textContent = "（" + ({"0.65":"很慢","0.8":"慢速","0.95":"常速"})[settings.speed] + "）";
  $("#chk-autospeak").checked = settings.autoSpeak;
  updateVolumeUI();
}
function updateVolumeUI() {
  $("#volume-control").value = String(settings.volume);
  $("#volume-value").textContent = settings.volume + "%";
  const volumeLabel = settings.volume === 0 ? "静音" : settings.volume + "%";
  $("#btn-volume small").textContent = " " + volumeLabel;
  $("#btn-volume").setAttribute("aria-label","音量 " + volumeLabel);
  $("#volume-note").textContent = AudioOutput.description(settings.audioSource === "browser");
}
function changeVolume(value) {
  settings.volume = AudioOutput.setVolume(value);
  if (currentUtterance) currentUtterance.volume = Math.min(1, settings.volume / 100);
  saveSettings(); updateVolumeUI();
}
function openDialog(id) { stopSpeaking(); $("#"+id).showModal(); }
function bindEvents() {
  $(".brand").addEventListener("click", event => {event.preventDefault(); chooseClass();});
  $("#btn-home").addEventListener("click", showCatalog);
  $("#study-home").addEventListener("click", returnHome);
  $("#study-class").addEventListener("click", chooseClass);
  $("#study-help").addEventListener("click", () => openDialog("dialog-help"));
  $("#btn-change-class").addEventListener("click", chooseClass);
  $$("[data-level]").forEach(button => button.addEventListener("click", () => openClass(button.dataset.level)));
  $("#btn-volume").addEventListener("click", () => {updateVolumeUI(); $("#dialog-volume").showModal();});
  $("#volume-control").addEventListener("input", event => changeVolume(event.target.value));
  $$("[data-volume]").forEach(button => button.addEventListener("click", () => changeVolume(button.dataset.volume)));
  $("#volume-test").addEventListener("click", () => {AudioOutput.unlock();playSequence(["Hello! Nice to meet you."],$("#volume-test"));});
  $("#btn-open-settings").addEventListener("click", () => {refreshVoices(); openDialog("dialog-settings");});
  $("#btn-help").addEventListener("click", () => openDialog("dialog-help"));
  $$(".close-dialog").forEach(button => button.addEventListener("click", () => button.closest("dialog").close()));
  $$("dialog").forEach(dialog => dialog.addEventListener("close", () => {if(dialog.id !== "dialog-volume") stopSpeaking();}));
  $("#dialog-done").addEventListener("cancel", event => {event.preventDefault(); returnHome();});
  $("#btn-start-practice").addEventListener("click", () => enterPractice(progress.index));
  $("#btn-open-practice").addEventListener("click", () => showScreen("lesson"));
  $("#btn-back-lesson").addEventListener("click", () => showScreen("lesson"));
  $("#btn-play-all").addEventListener("click", () => playSequence(currentLesson.items.map(teachingInput),$("#btn-play-all")));
  $("#btn-say-phrase").addEventListener("click", event => {
    if (event.currentTarget.dataset.playing === "true") stopSpeaking();
    else speakWholePhrase();
  });
  $("#btn-say-words").addEventListener("click", speakWordByWord);
  $$(".stop-audio").forEach(button => button.addEventListener("click", stopSpeaking));
  $("#btn-record").addEventListener("click", () => startRecording());
  $("#btn-stop").addEventListener("click", finishRecording);
  $("#btn-cancel-assessment").addEventListener("click",cancelAssessmentKeepRecording);
  $("#btn-retry").addEventListener("click", () => {resetRecordUI(); startRecording();});
  $("#btn-play-mine").addEventListener("click", () => playMyRecording());
  $("#btn-next").addEventListener("click", goNext);
  $("#btn-prev").addEventListener("click", () => {if(currentIndex>0) enterPractice(currentIndex-1);});
  $("#btn-close-done").addEventListener("click", () => showScreen("home"));
  $("#btn-done-rest").addEventListener("click", () => showScreen("home"));
  $("#btn-done-continue").addEventListener("click", () => enterPractice(progress.index));
  $("#btn-done-again").addEventListener("click", () => enterPractice(completedGroup*GROUP_SIZE));
  $("#sel-fontsize").addEventListener("change", event => {settings.fontScale=event.target.value;saveSettings();updateSettingsUI();});
  $("#sel-speed").addEventListener("change", event => {settings.speed=event.target.value;saveSettings();updateSettingsUI();});
  $("#sel-voice").addEventListener("change", event => {settings.voiceURI=event.target.value;saveSettings();});
  $("#sel-audio-source").addEventListener("change",event=>{stopSpeaking();settings.audioSource=event.target.value;saveSettings();updateVolumeUI();$("#sel-voice").disabled=settings.audioSource!=="browser";});
  $("#sel-analysis-mode").addEventListener("change",event=>{stopRecSoft();settings.analysisMode=event.target.value;saveSettings();resetRecordUI();});
  $("#chk-autospeak").addEventListener("change", event => {settings.autoSpeak=event.target.checked;saveSettings();});
  $("#chk-recognition").addEventListener("change", event => {settings.recognition=event.target.checked;saveSettings();setSupportNote();});
  $("#btn-test-voice").addEventListener("click", () => playSequence(["Hello! Nice to meet you."],$("#btn-test-voice")));
}
function init() {
  bindEvents(); bindCourseEvents(); bindSoundEvents(); updateSettingsUI(); refreshVoices();
  $("#sel-audio-source").value=settings.audioSource;$("#sel-voice").disabled=settings.audioSource!=="browser";
  document.addEventListener("speech-services-ready",setSupportNote);void SpeechServices.init();
  if(window.speechSynthesis) speechSynthesis.addEventListener("voiceschanged", refreshVoices);
  $("#wechat-guide").hidden = !/MicroMessenger/i.test(navigator.userAgent);
  showScreen("classes");
  window.addEventListener("pagehide", () => {stopSpeaking();stopRecSoft();});
  document.addEventListener("visibilitychange", () => {if(document.hidden) {stopSpeaking();if(rec) {const owner=rec.owner;stopRecSoft();if(owner==="practice")resetRecordUI();else {$("#sound-rec").textContent="🎤 录下我读的声音";$("#sound-rec-status").textContent="已停止录音，可以重新录。";}}}});
}
document.addEventListener("DOMContentLoaded", init);
