/* Static Qwen clips; optional loopback Azure gateway. No client-side secrets. */
"use strict";
const SpeechServices = (() => {
  const cache = new Map();
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
  let health = {localPreview:false,assessment:{ready:false,configured:false}};
  function key(text) { return String(text).normalize("NFKC").replace(/[’‘]/g,"'").replace(/[–—]/g,"-").replace(/\s+/g," ").trim().toLowerCase(); }
  function json(url) {
    if (!cache.has(url)) cache.set(url, (async () => {
      const controller = new AbortController(); const timer=setTimeout(()=>controller.abort(),4000);
      try { const r=await fetch(url,{signal:controller.signal,cache:"no-cache"}); if(!r.ok) return null; return await r.json(); }
      catch { return null; } finally {clearTimeout(timer);}
    })());
    return cache.get(url);
  }
  async function loadCourse(courseId) {
    const manifest=await json("assets/speech/manifest.json");
    if (!manifest) return {manifest:null,course:null,shared:null};
    const [course,shared]=await Promise.all([manifest.courses[courseId]?json(manifest.courses[courseId]):null,json(manifest.shared)]);
    return {manifest,course,shared};
  }
  async function clip(text,courseId,speechKey=null) {
    const data=await loadCourse(courseId); const k=speechKey||key(text);
    return data.course?.clips?.[k] || data.shared?.clips?.[k] || null;
  }
  async function init() {
    if (local) health=await json("/api/health") || health;
    document.dispatchEvent(new CustomEvent("speech-services-ready"));
    return health;
  }
  async function assess(blob,session,signal) {
    const response=await fetch("/api/assess",{method:"POST",signal,headers:{"Content-Type":blob.type||"audio/webm","X-Course-Id":session.courseId,"X-Item-Index":String(session.itemIndex),"X-Request-Id":session.requestId},body:blob});
    let result;
    try {result=await response.json();} catch {throw new Error("评测服务没有返回有效结果，可以重试或继续学习。");}
    if(!response.ok) throw new Error(result.message||"发音评测暂时不可用，可以回放或继续学习。");
    if(result.requestId!==session.requestId || result.provider!=="azure-pronunciation" || result.language!=="en-US" || !result.usable) throw new Error("这次没有得到可用的英语发音结果，请重试或继续学习。");
    return result;
  }
  function cancel(requestId) {
    if(local&&requestId) fetch("/api/cancel",{method:"POST",headers:{"X-Request-Id":requestId},keepalive:true}).catch(()=>{});
  }
  return {key,loadCourse,clip,init,assess,cancel,get health(){return health;},local};
})();
