/* Reflowed course pages, source pictures and independent page bookmarks. */
"use strict";
function cleanSpeakText(text) { return String(text).replace(/^\s*Person\s*\d+\s*[:：]?\s*/i, "").split(/[\u4e00-\u9fff]/)[0].replace(/[·（(\s]+$/, "").trim(); }
function pptEnglishText(slide) {
  return [slide.head, ...(slide.lines || [])].map(line => line?.speechKey?teachingInput(line):cleanSpeakText(line?.readEn ?? line?.en ?? "")).filter(Boolean);
}
function lineHtml(line, heading = false) {
  const text = cleanSpeakText(line.readEn ?? line.en ?? "");
  return '<div class="ppt-line">' + (text ? '<button class="btn btn-soft" data-read="' + escapeHtml(text) + '" data-speech-key="' + escapeHtml(line.speechKey||"") + '" aria-label="朗读 ' + escapeHtml(text) + '">🔊 听</button>' : '') + '<div class="ppt-line-body">' +
    (line.en ? '<' + (heading ? 'h2' : 'p') + ' class="ppt-en" lang="en">' + escapeHtml(line.displayEn||line.en) + '</' + (heading ? 'h2' : 'p') + '>' : '') +
    (line.zh ? '<p class="ppt-zh">' + escapeHtml(line.zh) + '</p>' : '') +
    (line.translationNote ? '<p class="source-note">'+escapeHtml(line.translationNote)+'</p>' : '') +
    (line.hint ? '<details class="pinyin"><summary>展开中文谐音提示</summary><p>'+escapeHtml(line.hint)+'</p><p>仅供记忆参考，学发音请多听示范音。</p></details>' : '') +
    (line.py ? '<details class="pinyin"><summary>中文拼音参考</summary><p class="ppt-py">' + escapeHtml(line.py) + '</p></details>' : '') + '</div></div>';
}
function renderPpt() {
  stopSpeaking();
  const slides = currentLesson.slides;
  const pptIndex = progress.pptIndex;
  const slide = slides[pptIndex];
  const directory = $("#ppt-directory");
  directory.replaceChildren();
  slides.forEach((s,i) => directory.add(new Option((i+1) + '. ' + (s.head?.zh || s.head?.en || "课堂内容"),String(i))));
  $("#ppt-page").textContent = (pptIndex+1) + "／" + slides.length;
  directory.value = String(pptIndex);
  $("#ppt-prev").disabled = pptIndex === 0; $("#ppt-next").disabled = pptIndex === slides.length-1;
  let html = '<article class="ppt-card"><p class="source-note">' + escapeHtml(courseDisplayTitle()) + ' · 原课件第 ' + (pptIndex+1) + ' 页</p>';
  if (pptEnglishText(slide).length) html += '<button class="btn btn-soft" id="ppt-speak">🔊 朗读本页英文</button>';
  if (slide.head) html += lineHtml(slide.head,true);
  html += '<div class="ppt-lines">' + (slide.lines || []).map(line => lineHtml(line)).join('') + '</div>';
  if (slide.note) html += '<p class="ppt-note-inner">' + escapeHtml(slide.note) + '</p>';
  const pictures = slide.images.filter(im => !im.decorative);
  for (const picture of pictures) html += '<figure class="course-figure"><button class="picture-button" data-image="' + escapeHtml(picture.src) + '" data-description="' + escapeHtml(picture.alt) + '" aria-label="放大：' + escapeHtml(picture.alt) + '"><img src="' + escapeHtml(picture.src) + '" alt="' + escapeHtml(picture.alt) + '" width="' + picture.width + '" height="' + picture.height + '" loading="lazy" decoding="async"></button><figcaption>' + escapeHtml(picture.alt) + ' · 点图片放大</figcaption></figure>';
  // Preserve every source text shape, including grouped objects and ambiguous text.
  if (slide.sourceTexts?.length) html += '<details class="source-text"><summary>查看本页原文（含原中文拼音）</summary>' + slide.sourceTexts.map(t => '<p>' + escapeHtml(t) + '</p>').join('') + '</details>';
  $("#ppt-stage").innerHTML = html + '</article>';
  $("#ppt-audio-note").textContent = "";
}
function changePpt(index) {
  if (index < 0 || index >= currentLesson.slides.length) return;
  progress.pptIndex = index; saveProgress(); renderPpt();
}
function bindCourseEvents() {
  $("#ppt-directory").addEventListener("change", event => changePpt(Number(event.target.value)));
  $("#btn-open-ppt").addEventListener("click", () => {if (!courseLoading && totalItems) showScreen("ppt");});
  $("#ppt-prev").addEventListener("click", () => changePpt(progress.pptIndex-1));
  $("#ppt-next").addEventListener("click", () => changePpt(progress.pptIndex+1));
  $("#ppt-stage").addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.dataset.image) {
      stopSpeaking();
      $("#expanded-image").src = button.dataset.image;
      $("#expanded-image").alt = button.dataset.description;
      $("#image-description").textContent = button.dataset.description;
      $("#dialog-image").showModal();
    } else if (button.dataset.read) playSequence([button.dataset.speechKey?{text:button.dataset.read,speechKey:button.dataset.speechKey,letterName:true}:button.dataset.read],button);
    else if (button.id === "ppt-speak") playSequence(pptEnglishText(currentLesson.slides[progress.pptIndex]),button);
  });
}
