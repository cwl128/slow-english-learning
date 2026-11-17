/* One volume control for teaching clips and temporary recording playback. */
"use strict";
const AudioOutput = (() => {
  let volume = 100;
  let context = null;
  let gain = null;
  let compressor = null;
  let limiter = null;
  let unsupported = false;
  const sources = new WeakMap();
  const media = new Set();
  function clamp(value) {
    const number = Number(value);
    return Number.isFinite(number) ? Math.max(0, Math.min(300, number)) : 100;
  }
  function graph() {
    if (context) return true;
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!Context) { unsupported = true; return false; }
    try {
      context = new Context();
      gain = context.createGain();
      compressor = context.createDynamicsCompressor();
      compressor.threshold.value = -4;
      compressor.knee.value = 4;
      compressor.ratio.value = 20;
      compressor.attack.value = 0.003;
      compressor.release.value = 0.2;
      limiter = context.createWaveShaper();
      const curve = new Float32Array(4097);
      for (let i = 0; i < curve.length; i++) {
        const x = i * 2 / (curve.length - 1) - 1;
        const a = Math.abs(x);
        curve[i] = a <= 0.85 ? x : Math.sign(x) * (0.85 + 0.13 * (1 - Math.exp(-(a - 0.85) / 0.13)));
      }
      limiter.curve = curve;
      limiter.oversample = "2x";
      gain.connect(compressor);
      compressor.connect(limiter);
      limiter.connect(context.destination);
      gain.gain.value = volume / 100;
      return true;
    } catch {
      try { context?.close(); } catch {}
      context = gain = compressor = limiter = null;
      unsupported = true;
      return false;
    }
  }
  function unlock() {
    if (!graph()) return;
    if (context.state === "suspended") context.resume().catch(() => {});
  }
  function prepare(audio) {
    media.add(audio);
    unlock();
    if (context && gain) {
      try {
        if (!sources.has(audio)) {
          const source = context.createMediaElementSource(audio);
          source.connect(gain);
          sources.set(audio, source);
        }
        audio.volume = 1;
        return true;
      } catch { unsupported = true; }
    }
    audio.volume = Math.min(1, volume / 100);
    return false;
  }
  function release(audio) {
    const source = sources.get(audio);
    if (source) { try { source.disconnect(); } catch {} sources.delete(audio); }
    media.delete(audio);
  }
  function setVolume(value) {
    volume = clamp(value);
    if (gain) gain.gain.setTargetAtTime(volume / 100, context.currentTime, 0.03);
    for (const audio of media) audio.volume = sources.has(audio) ? 1 : Math.min(1, volume / 100);
    return volume;
  }
  function description(browserVoice = false) {
    if (volume === 0) return "网页声音已静音。";
    if (browserVoice && volume > 100) return "浏览器声音以 100% 为上限；选择千问示范音可使用声音增强。";
    if (unsupported && volume > 100) return "此浏览器暂不支持声音增强，当前按 100% 播放。可换用 Chrome、Safari 或系统浏览器。";
    return volume > 100 ? "已开启声音增强。设备音量也会影响听到的大小。" : "100% 是原始音量；还可向右调大声音。";
  }
  return {clamp, unlock, prepare, release, setVolume, description, get volume() { return volume; }};
})();
