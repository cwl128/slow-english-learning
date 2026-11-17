const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require('node:path').join(__dirname, '../js/audio-output.js'), 'utf8');
function environment(supported = true) {
  const nodes = []; const contexts = [];
  function node(kind) {
    const item = {kind, connections:[], disconnects:0, connect(next) { this.connections.push(next); }, disconnect() { this.disconnects++; }};
    nodes.push(item); return item;
  }
  class Context {
    constructor() { this.state='suspended'; this.currentTime=0; this.destination=node('destination'); contexts.push(this); }
    createGain() { const n=node('gain'); n.gain={value:1,setTargetAtTime(value) { this.value=value; }}; return n; }
    createDynamicsCompressor() { const n=node('compressor'); for (const k of ['threshold','knee','ratio','attack','release']) n[k]={value:0}; return n; }
    createWaveShaper() { return node('limiter'); }
    createMediaElementSource(audio) { const n=node('source'); n.audio=audio; return n; }
    resume() { this.state='running'; return Promise.resolve(); }
    close() { this.state='closed'; return Promise.resolve(); }
  }
  const context={window:supported ? {AudioContext:Context} : {},Float32Array,WeakMap,Set,Math,Number};
  vm.createContext(context); vm.runInContext(source,context);
  return {output:vm.runInContext('AudioOutput',context),nodes,contexts};
}
let count=0;
function check(name,fn) { fn(); count++; console.log('PASS '+name); }
check('音量限制为0—300，异常值恢复100',()=>{
  const {output}=environment(); assert.equal(output.clamp(-10),0); assert.equal(output.clamp(450),300); assert.equal(output.clamp(NaN),100);
});
check('初始化和保存音量不会自动创建音频上下文',()=>{
  const {output,contexts}=environment(); output.setVolume(200); assert.equal(contexts.length,0);
});
check('300%会应用真实三倍增益，并连接压缩与限幅节点',()=>{
  const {output,nodes}=environment(); output.setVolume(300); const audio={volume:1}; assert.equal(output.prepare(audio),true);
  const gain=nodes.find(n=>n.kind==='gain'),compressor=nodes.find(n=>n.kind==='compressor'),limiter=nodes.find(n=>n.kind==='limiter');
  assert.equal(gain.gain.value,3); assert.equal(gain.connections[0],compressor); assert.equal(compressor.connections[0],limiter);
  assert.equal(compressor.threshold.value,-4); assert.ok(compressor.ratio.value>=20);
  assert.ok(Math.max(...limiter.curve)<1); assert.ok(Math.min(...limiter.curve)>-1); assert.equal(limiter.curve[2048],0);
  assert.equal(audio.volume,1);
});
check('播放过程中音量变化会更新增益，静音时为零',()=>{
  const {output,nodes}=environment(); output.prepare({volume:1}); output.setVolume(180); assert.equal(nodes.find(n=>n.kind==='gain').gain.value,1.8);
  output.setVolume(0); assert.equal(nodes.find(n=>n.kind==='gain').gain.value,0);
});
check('同一播放只创建一个媒体节点，结束后断开并释放',()=>{
  const {output,nodes}=environment(); const audio={volume:1}; output.prepare(audio); output.prepare(audio);
  const sources=nodes.filter(n=>n.kind==='source'); assert.equal(sources.length,1); output.release(audio); assert.equal(sources[0].disconnects,1);
});
check('不支持增强时按100%上限播放，并如实提示',()=>{
  const {output}=environment(false); output.setVolume(300); const audio={volume:0}; assert.equal(output.prepare(audio),false); assert.equal(audio.volume,1);
  assert.match(output.description(),/暂不支持声音增强/); output.setVolume(30); assert.equal(audio.volume,0.3); output.setVolume(0); assert.equal(audio.volume,0);
});
check('浏览器合成不能冒充增强功能',()=>{
  const {output}=environment(); output.setVolume(300); assert.match(output.description(true),/以 100% 为上限/);
});
console.log(`${count} audio output checks passed. These verify software, not device loudness.`);
