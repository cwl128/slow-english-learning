/* 保留原课堂内容，以可操作的目录代替小圆点。 */
"use strict";
let pptIndex = 0;
function cleanSpeakText(text) { return String(text).replace(/^\s*Person \d+\s*[:：]\s*/i, "").trim(); }
function pptEnglishText(slide) {
  return [slide.head?.en, ...(slide.lines || []).map(line => cleanSpeakText(line.en || ""))].filter(Boolean);
}
function renderPpt() {
  stopSpeaking();
  const slide = PPT_SLIDES[pptIndex];
  $("#ppt-page").textContent = (pptIndex+1) + "／" + PPT_SLIDES.length;
  $("#ppt-directory").value = String(pptIndex);
  $("#ppt-prev").disabled = pptIndex === 0; $("#ppt-next").disabled = pptIndex === PPT_SLIDES.length-1;
  let html = '<article class="ppt-card">';
  if (pptEnglishText(slide).length) html += '<button class="btn btn-soft" id="ppt-speak">🔊 朗读本页英文</button>';
  if (slide.head) {
    html += '<div class="ppt-head">';
    if (slide.head.en) html += '<h2 class="ppt-title" lang="en">' + escapeHtml(slide.head.en) + '</h2>';
    if (slide.head.zh) html += '<p class="ppt-zh">' + escapeHtml(slide.head.zh) + '</p>';
    if (slide.head.py) html += '<p class="ppt-py">' + escapeHtml(slide.head.py) + '</p>';
    html += '</div>';
  }
  html += '<div class="ppt-lines">';
  (slide.lines || []).forEach(line => {
    html += '<div class="ppt-line">';
    const text = cleanSpeakText(line.en || "");
    if (text) html += '<button class="btn btn-soft" data-read="' + escapeHtml(text) + '" aria-label="朗读 ' + escapeHtml(text) + '">🔊 听</button>';
    html += '<div class="ppt-line-body">';
    if (line.en) html += '<span class="ppt-en" lang="en">' + escapeHtml(line.en) + '</span>';
    if (line.zh) html += '<span class="ppt-zh">' + escapeHtml(line.zh) + '</span>';
    if (line.py) html += '<span class="ppt-py">' + escapeHtml(line.py) + '</span>';
    html += '</div></div>';
  });
  html += '</div>';
  if (slide.note) html += '<p class="ppt-note-inner">' + escapeHtml(slide.note) + '</p>';
  $("#ppt-stage").innerHTML = html + '</article>';
  $("#ppt-audio-note").textContent = "";
}
function bindCourseEvents() {
  const directory = $("#ppt-directory");
  PPT_SLIDES.forEach((slide,index) => directory.add(new Option((index+1) + '. ' + (slide.head?.zh || slide.head?.en || "课堂练习"),String(index))));
  directory.addEventListener("change", event => {pptIndex=Number(event.target.value); renderPpt();});
  $("#btn-open-ppt").addEventListener("click", () => showScreen("ppt"));
  $("#ppt-prev").addEventListener("click", () => {if(pptIndex>0) {pptIndex--;renderPpt();}});
  $("#ppt-next").addEventListener("click", () => {if(pptIndex<PPT_SLIDES.length-1) {pptIndex++;renderPpt();}});
  $("#ppt-stage").addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.dataset.read) playSequence([button.dataset.read],button);
    else if (button.id === "ppt-speak") playSequence(pptEnglishText(PPT_SLIDES[pptIndex]),button);
  });
}
