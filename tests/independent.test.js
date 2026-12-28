const test = require('node:test');
const assert = require('node:assert/strict');
const {practice, expected} = require('../miniprogram/pages/math/practice');
const {links} = require('../miniprogram/pages/draw/draft');
const sound = require('../miniprogram/utils/playaudio');
const storage = new Map();
const userInfo = {userPhone:'one'};
const app = {globalData:{userInfo,apiBaseUrl:'http://test'}};
global.getApp = () => app;
global.wx = {
  setStorageSync(k,v) { storage.set(k,structuredClone(v)); },
  getStorageSync(k) { return structuredClone(storage.get(k)); },
  removeStorageSync(k) { storage.delete(k); },
};
const setData = function(d) { Object.assign(this.data, d); };

test('math keeps the selection, reveals the answer only at the third miss and accepts zero', () => {
  const page = {...practice, data:{num1:4,num2:4,operator:'-',result:3},setData,sayHint() {}};
  for (let i=1; i<=3; i++) {
    page.nextCheck = 0;
    page.onConfirm();
    assert.equal(page.data.suggested, i===3 ? 0 : null);
    assert.equal(page.data.result,3);
  }
  page.nextCheck = 0;
  page.data.result = 0;
  page.onConfirm();
  assert.ok(page.data.solved);
  page.resetPractice();
  assert.equal(page.data.misses,0);
  assert.equal(expected({num1:2,num2:3}),'small');
  assert.equal(expected({num1:5,num2:3}),'big');
  assert.equal(expected({num1:5,num2:5}),'same');
  assert.equal(expected({num1:5,num2:3,operator:'+'}),8);
});

test('drawing survives temporary navigation but is discarded on exit, including undo history', () => {
  let draw;
  global.Page = value => { draw = value; };
  require('../miniprogram/pages/draw/draw');
  const page = {...draw,data:{...draw.data},ctx:{fillRect(){}},setData,repaint(){}};
  wx.getWindowInfo = () => ({windowWidth:375, windowHeight:667});
  storage.set('art-v1:one', [[false,100,500]]);
  page.onLoad();
  assert.deepEqual(page.strokes,[]);
  page.strokes=[[false,500,500,400,400]];
  page.handleTouchEnd();
  assert.deepEqual(storage.get('art-v1:one'),[[false,100,500]]);
  page.clearCanvas();
  assert.equal(page.strokes.length,0);
  page.undo();
  page.onHide();
  assert.equal(page.strokes.length,1);
  const chars = require('../miniprogram/utils/hanzi-char-data');
  Object.values(links).forEach(ch => assert.ok(chars[ch],ch));
  let url;
  wx.navigateTo = opts => {url=opts.url;};
  page.data.letterLink = links.apple;
  page.explore({currentTarget:{dataset:{action:'write'}}});
  assert.match(decodeURIComponent(url),/character=果/);
  page.lastChtag='苹果';
  page.explore({currentTarget:{dataset:{action:'count'}}});
  assert.equal(app.globalData.countCard.name,'苹果');
  assert.match(url,/math\/count/);
  page.onUnload();
  assert.deepEqual(page.strokes,[]);
  app.globalData.paintReference = {id:'work1',image:'original.jpg'};
  storage.set('art-v1:one:work1', [[true,300,100]]);
  page.onLoad({reference:'1'});
  assert.equal(page.data.referenceImage,'original.jpg');
  assert.deepEqual(page.strokes,[]);
  page.strokes=[[false,100,500]];
  page.clearCanvas();
  page.onUnload();
  assert.equal(page.cleared,null);
  page.onLoad();
  page.undo();
  assert.deepEqual(page.strokes,[]);
});

test('late audio response cannot interrupt newer speech', async () => {
  const pending = [], played = [];
  wx.request = opt => pending.push(opt);
  wx.createInnerAudioContext = () => ({
    onEnded() {},onError() {},destroy() {},set src(value) { played.push(value); }
  });
  sound.speak('old');
  sound.speak('new');
  pending[1].success({data:{response:{data:'new.mp3'}}});
  pending[0].success({data:{response:{data:'old.mp3'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(played,['http://test/audio/new.mp3']);
  sound.stopAudio();
});

test('touch after 60s idle restarts activity without resetting foreground usage', async t => {
  let now = 100000, page;
  t.mock.method(Date,'now',()=> now);
  global.Page = opts => {page=opts;};
  const rows = [];
  wx.showLoading = wx.hideLoading = () => {};
  wx.request = req => {
    rows.push(...req.data.items);
    req.success({statusCode:200,data:{response:{server_ms:now,remaining_ms:200000}}});
  };
  app.globalData.studyToken='token';
  require('../miniprogram/utils/study-tracker').studyPage('english','英语',{data:{}});
  page.onShow();
  await new Promise(resolve=>setImmediate(resolve));
  now += 90000;
  page.noteActivity();
  now += 4000;
  page.onHide();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(rows[0].elapsed,94000);
  assert.equal(rows[0].active,64000);
});


test('pace uses separate skills and accounts and never advances on a hint', () => {
  const pace = require('../miniprogram/pages/math/pace');
  const p = { data:{misses:0}, recordStudy(){} };
  for (let i=0; i<3; i++) {
    assert.equal(pace.begin(p,'a'),3);
    p.assisted = i === 2;
    pace.complete(p,'a');
  }
  for (let i=0; i<3; i++) {
    assert.equal(pace.begin(p,'a'),3);
    pace.complete(p,'a');
  }
  assert.equal(pace.begin(p,'a'),5);
  assert.equal(pace.begin(p,'b'),3);
  userInfo.userPhone='two';
  assert.equal(pace.begin(p,'a'),3);
  userInfo.userPhone='one';
  assert.equal(pace.begin(p,'a'),5);
  pace.miss(p);
  p.data.misses = 1;
  pace.miss(p);
  assert.equal(pace.begin(p,'a'),3);
  for (const op of ['+','-']) for (const limit of [3,5,10]) {
    for (let i=0;i<60;i++) {
      const problem=pace.problem(limit,op);
      assert.ok(expected(problem)>=0 && expected(problem)<=limit);
    }
  }
});

test('basket drop outside, drop inside, tap, no duplicate transfer, empty basket', () => {
  let options;
  global.Page = value => {options=value;};
  require('../miniprogram/pages/math/basket/basket');
  const events=[];
  const page = {...options,data:{...options.data},setData,sayHint(){},
    recordStudy(...args) {events.push(args);}, measure(){this.destination={left:10,right:200,top:110,bottom:190};}};
  const start = {currentTarget:{dataset:{id:0}},touches:[{clientX:20,clientY:20}]};
  page.onLoad();
  page.setData({num1:1,num2:1,answer:2,apples:[{id:0,inside:false},{id:1,inside:true}]});
  page.start(start);
  page.move({touches:[{clientX:20,clientY:60}]});
  page.end({changedTouches:[{clientX:20,clientY:60}]});
  assert.equal(page.data.moves,0);
  page.start(start);
  page.move({touches:[{clientX:20,clientY:140}]});
  page.end({changedTouches:[{clientX:20,clientY:140}]});
  page.transfer(0);
  assert.equal(page.data.moves,1);
  assert.ok(page.data.apples.every(a=>a.inside));
  page.answerTap({currentTarget:{dataset:{value:2}}});
  page.answerTap({currentTarget:{dataset:{value:2}}});
  assert.equal(events.length,1);
  page.switchMode({currentTarget:{dataset:{op:'-'}}});
  page.setData({num1:1,num2:1,answer:0,apples:[{id:0,inside:true}]});
  page.start(start);
  page.end({changedTouches:start.touches});
  assert.equal(page.data.apples[0].inside,false);
  page.answerTap({currentTarget:{dataset:{value:0}}});
  assert.equal(events.length,2);
  assert.ok(page.data.solved);
});


