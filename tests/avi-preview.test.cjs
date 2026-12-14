const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const tick = () => new Promise(resolve => setImmediate(resolve));

test('AVI preview requests the seeked window and evicts old decoded segments', async () => {
  class Buffer extends EventTarget {
    constructor() { super(); this.ranges=[]; this.timestampOffset=0; }
    get buffered() { const r=this.ranges; return {length:r.length,start:i=>r[i][0],end:i=>r[i][1]}; }
    appendBuffer() { this.ranges.push([this.timestampOffset,this.timestampOffset+10]); this.ranges.sort((a,b)=>a[0]-b[0]); queueMicrotask(()=>this.dispatchEvent(new Event('updateend'))); }
    remove(from,to) { this.ranges=this.ranges.filter(([a,b])=>b>to || a<from); queueMicrotask(()=>this.dispatchEvent(new Event('updateend'))); }
  }
  let source;
  class Media extends EventTarget {
    static isTypeSupported() { return true; }
    constructor() { super(); source=this; }
    addSourceBuffer() { return this.buffer=new Buffer(); }
  }
  const requested=[], video=new EventTarget(); video.currentTime=0;
  const context=vm.createContext({window:{MediaSource:Media},document:{getElementById:()=>({hidden:true})},URL:{createObjectURL:()=> 'blob:test',revokeObjectURL:()=>{}},AbortController,api:async()=>({duration:100}),fetch:async url=>{requested.push(url);return {ok:true,arrayBuffer:async()=>new ArrayBuffer(4)};}});
  vm.runInContext(fs.readFileSync('frontend/avi-preview.js','utf8'),context);
  const cleanup=context.configureAviPreview(video,'project');
  source.dispatchEvent(new Event('sourceopen'));
  for(let i=0;i<5;i++) await tick();
  assert.ok(requested.some(url=>url.endsWith('start=0')));
  assert.ok(requested.some(url=>url.endsWith('start=10')));
  video.currentTime=70; video.dispatchEvent(new Event('seeking'));
  for(let i=0;i<5;i++) await tick();
  assert.ok(requested.some(url=>url.endsWith('start=70')));
  assert.ok(source.buffer.ranges.every(([start])=>start>=40));
  cleanup();
});
