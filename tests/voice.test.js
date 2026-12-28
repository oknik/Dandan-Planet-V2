const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const sound = require('../miniprogram/utils/playaudio');
const wait = () => new Promise(resolve => setImmediate(resolve));
global.getApp = () => ({globalData:{apiBaseUrl:'http://test'}});
let played, requests, end;
test.beforeEach(() => {
  played = [];
  requests = [];
  global.wx = {
    request(opts) { requests.push(opts); },
    createInnerAudioContext() {
      return {
        onError(){}, onEnded(fn){ end = fn; }, destroy(){},
        play(){ played.push(this.src); }
      };
    }
  };
});
test.afterEach(() => sound.stopAudio());
const reply = (index, data) => requests[index].success({data:{response:{data}}});

test('both languages start loading at once, play in order, and reuse requests',async () => {
  const pair = [['rabbit',3],['兔子',2]];
  sound.speak(pair);
  sound.speak(pair);
  assert.equal(requests.length,2);
  assert.equal(sound.busy(),true);
  reply(0,'rabbit.mp3');
  await wait();
  assert.deepEqual(played,['http://test/audio/rabbit.mp3']);
  end();
  assert.equal(sound.busy(),true);
  reply(1,'tu.mp3');
  await wait();
  assert.equal(played[1],'http://test/audio/tu.mp3');
  end();
  assert.equal(sound.busy(),false);
  sound.speak([['rabbit',5]]);
  await wait();
  assert.equal(requests.length,2);
  assert.equal(played.length,3);
});

test('reject legacy system WAV even on an older server and allow retry',async () => {
  let errors = 0;
  sound.speak('重试一次',()=>errors++);
  reply(0,'fallback.wav');
  await wait();
  assert.equal(errors,1);
  assert.deepEqual(played,[]);
  sound.speak('重试一次');
  reply(1,'child.mp3');
  await wait();
  assert.equal(played.length,1);
});

test('book prefetch is silent, shared and cancellable while pending',async () => {
  const jobs = [];
  wx.downloadFile = opts => jobs.push(opts);
  const url = '/static/child/read/world/0327/2-en.mp3';
  sound.preload([url]);
  sound.audioPlayer(url);
  sound.stopAudio();
  jobs[0].success({statusCode:200,tempFilePath:'wxfile://voice.mp3'});
  await wait();
  assert.deepEqual(played,[]);
  sound.audioPlayer(url);
  await wait();
  assert.equal(jobs.length,1);
  assert.deepEqual(played,['wxfile://voice.mp3']);
});

test('bundled voices play without synthesis or download requests',() => {
  const english = require('../miniprogram/pages/English/sounds');
  const chinese = require('../miniprogram/pages/Chinese/sounds');
  const guide = require('../miniprogram/utils/voices');
  for (const [word,cn] of Object.values(require('../miniprogram/pages/English/vocabulary')).flat()) {
    sound.speak([[word,5],[cn,2]],undefined,english);
    end();
    end();
  }
  for (const letter of 'ABCDEFGHIJKLMNOPQRSTUVWXYZ') sound.speak([[letter,3]],undefined,english);
  for (const char of Object.keys(require('../miniprogram/utils/hanzi-char-data'))) sound.speak(char,undefined,chinese);
  for (const key of Object.keys(guide)) sound.speak(key.slice(3));
  assert.deepEqual(requests,[]);
  for (const src of played) {
    assert.match(src,/^\/(pages|utils)\//);
    assert.ok(fs.statSync(path.join(__dirname,'..','miniprogram',src)).size>512,src);
  }
});
