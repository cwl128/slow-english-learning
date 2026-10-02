/* 五类易混音：听音选词与本地录音回放，不以识别文字判断音素。 */
"use strict";
const soundGroups = SOUND_GROUPS.map(group => ({
  label: group.name, tip: group.tip,
  pairs: group.pairs.map(pair => [[pair.a, pair.az], [pair.b, pair.bz]])
}));
let soundGroup = 0;
let soundQuestion = 0;
let soundAnswer = 0;
let soundAnswered = false;
let soundCorrect = 0;
let soundHeard = false;
let soundFinished = false;
let soundRound = [];
function startSoundGroup(index) {
  stopSpeaking(); stopRecSoft(); soundGroup = index; soundQuestion = 0; soundCorrect = 0;
  // 每一对的两个词各出现一次，随机排列，避免按顺序猜答案。
  soundRound = soundGroups[index].pairs.flatMap((pair,pairIndex) => [{pairIndex,answer:0},{pairIndex,answer:1}]);
  for (let i=soundRound.length-1;i>0;i--) {const j=Math.floor(Math.random()*(i+1));[soundRound[i],soundRound[j]]=[soundRound[j],soundRound[i]];}
  renderSound();
}
function renderSound() {
  if (!soundRound.length) { startSoundGroup(soundGroup); return; }
  stopSpeaking(); stopRecSoft(); soundFinished = false; soundAnswered = false; soundHeard = false;
  const group = soundGroups[soundGroup]; const question = soundRound[soundQuestion]; soundAnswer = question.answer;
  const pair = group.pairs[question.pairIndex];
  const groups = $("#sound-groups"); groups.replaceChildren();
  soundGroups.forEach((item,index) => {
    const button=document.createElement("button");button.type="button";button.className="btn btn-outline";button.textContent=item.label;button.setAttribute("aria-pressed",String(index===soundGroup));
    button.addEventListener("click",()=>startSoundGroup(index));groups.append(button);
  });
  $("#sound-progress").textContent = "第 " + (soundQuestion+1) + "／" + soundRound.length + " 题";
  $("#sound-score").textContent = "答对 " + soundCorrect + " 题";
  $("#sound-feedback").textContent="";$("#sound-audio-note").textContent="";$("#sound-rec-status").textContent="";$("#sound-play-mine").hidden=true;
  $("#sound-next").disabled = true;$("#sound-next").textContent=soundQuestion===soundRound.length-1?"本组完成 →":"下一题 →";
  $("#sound-rec").disabled = !recordingSupported(); $("#sound-rec").textContent = "🎤 录下我读的声音";
  if (!recordingSupported()) $("#sound-rec-status").textContent="这个浏览器暂时不能录音，您仍可听示范音、自己跟读。";
  $("#sound-tip").textContent=group.tip;
  const options=$("#sound-options");const follow=$("#sound-pair");options.replaceChildren();follow.replaceChildren();
  pair.forEach(([word,zh],index)=>{
    const button=document.createElement("button");button.type="button";button.className="btn btn-outline";button.innerHTML='<span lang="en">'+escapeHtml(word)+'</span><small>'+escapeHtml(zh)+'</small>';
    button.addEventListener("click",()=>{
      if (soundAnswered) return;
      if (!soundHeard) {$("#sound-feedback").textContent="先点“听一听”，再选您听到的词。";return;}
      soundAnswered=true;const correct=index===soundAnswer;if(correct)soundCorrect++;
      $("#sound-feedback").textContent=correct?"选对了！可以再听一遍，也可以继续。":"这次示范的是 “"+pair[soundAnswer][0]+"”。听听两个词的区别，再慢慢练。";
      $("#sound-score").textContent="答对 "+soundCorrect+" 题";$("#sound-next").disabled=false;
      $$("#sound-options button").forEach(option=>option.disabled=true);
    });options.append(button);
    const play=document.createElement("button");play.type="button";play.className="btn btn-soft";play.innerHTML='🔊 <span lang="en">'+escapeHtml(word)+'</span><small>'+escapeHtml(zh)+'</small>';
    play.addEventListener("click",()=>playSequence([word],play));follow.append(play);
  });
}
async function playSoundQuestion() {
  const currentQuestion=soundQuestion, currentGroup=soundGroup;
  const pair=soundGroups[soundGroup].pairs[soundRound[soundQuestion].pairIndex];
  if (rec) return;
  const played = await playSequence([pair[soundAnswer][0]],$("#sound-play"));
  if (played && screen==="sound" && currentQuestion===soundQuestion && currentGroup===soundGroup) soundHeard=true;
  else if (screen==="sound" && !window.speechSynthesis) {$("#sound-feedback").textContent="这个浏览器暂时不能朗读，请换浏览器完成听音选词。您仍可看词、自己跟读。";}
}
function bindSoundEvents() {
  $("#btn-open-sound").addEventListener("click",()=>showScreen("sound"));
  $("#sound-play").addEventListener("click",playSoundQuestion);$("#sound-replay").addEventListener("click",playSoundQuestion);
  $("#sound-next").addEventListener("click",()=>{
    if(soundFinished){startSoundGroup(soundGroup);return;}
    if(!soundAnswered)return;
    if(soundQuestion<soundRound.length-1){soundQuestion++;renderSound();}
    else {$("#sound-feedback").textContent="这一组练完了，答对 "+soundCorrect+"／"+soundRound.length+" 题。可以选择其他音组，或再练一遍。";$("#sound-next").textContent="再练这一组";soundFinished=true;}
  });
  $("#sound-rec").addEventListener("click",()=>{if(rec)finishRecording();else startRecording("sound");});
  $("#sound-play-mine").addEventListener("click",()=>playMyRecording(soundRecordingBlob));
}
