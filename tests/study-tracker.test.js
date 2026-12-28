const assert = require('node:assert/strict');
const test = require('node:test');
const {studyPage} = require('../miniprogram/utils/study-tracker');
const flush = () => new Promise(resolve => setImmediate(resolve));
let now = 100000;
let options;
let blocked;
let offline = false;
let remaining = 60000;
const store = new Map();
const rows = new Map();
const timers = new Map();
const app = {globalData: {studyToken:'test', userInfo:{userPhone:'123'}, apiBaseUrl:'http://local'}};
global.getApp = () => app;
global.Page = value => { options = value; };
global.wx = {
  showLoading() {}, hideLoading() {},
  reLaunch() { blocked = app.globalData.pause.message; },
  showModal({content}) { blocked = content; },
  getStorageSync: key => structuredClone(store.get(key)),
  setStorageSync: (key, value) => store.set(key, structuredClone(value)),
  request({success, fail, data}) {
    if (offline) return fail();
    for (const item of data.items) rows.set(item.id, item);
    success({statusCode:200, data:{response:{remaining_ms:remaining, server_ms:now,
      reason:remaining ? '' : 'daily'}}});
  }
};

test('selection, foreground, background, retries, heartbeat and expiry', async t => {
  t.mock.method(Date, 'now', () => now);
  t.mock.method(global, 'setTimeout', (fn, delay) => { timers.set(fn, delay); return fn; });
  t.mock.method(global, 'clearTimeout', fn => timers.delete(fn));
  studyPage('', '', {data:{}});
  options.onShow();
  await flush();
  now += 20000;
  options.onHide();
  assert.equal(rows.size, 0);
  studyPage('math', '数字', {data:{}});
  const page = options;
  page.onShow();
  await flush();
  now += 15000;
  [...timers].find(([,delay]) => delay === 15000)[0]();
  await flush();
  assert.equal([...rows.values()][0].elapsed, 15000);
  now += 600;
  offline = true;
  page.onHide();
  page.onUnload();
  await flush();
  now += 500000;
  offline = false;
  remaining = 4000;
  page.onShow();
  await flush();
  assert.equal([...rows.values()][0].elapsed, 15600);
  page.recordStudy('replay', 'fish');
  await flush();
  now += 4000;
  remaining = 0;
  [...timers].find(([,delay]) => delay === 4000)[0]();
  await flush();
  assert.match(blocked, /用完/);
  assert.equal(rows.size, 3);
  assert.equal([...rows.values()][2].elapsed, 4000);
  page.onUnload();
  page.onShow();
  await flush();
  assert.equal(rows.size, 3);
});

test('expired heartbeat token is renewed in place without restarting the task', async t => {
  store.set('child-device', 'device');
  const calls = [];
  let starts = 0;
  t.mock.method(wx, 'reLaunch', () => calls.push('redirect'));
  t.mock.method(wx, 'request', ({url, header, success, data}) => {
    if (url.endsWith('/auth/child-resume')) {
      calls.push(header['X-Child-Device']);
      return success({statusCode:200, data:{response:{userphone:'123', study_token:'new'}}});
    }
    calls.push(header['X-Study-Token']);
    if (calls.length === 2) return success({statusCode:401});
    success({statusCode:200, data:{response:{remaining_ms:60000, server_ms:now}}});
  });
  studyPage('math', '数字', {data:{}, onStudyReady() { starts++; }});
  const page = options;
  page.onShow();
  await flush();
  page.recordStudy('tap', '1');
  await flush();
  assert.deepEqual(calls, ['test', 'test', 'device', 'new']);
  assert.equal(starts, 1);
  assert.equal(app.globalData.studyToken, 'new');
  assert.deepEqual(store.get('study-pending-123'), []);
  page.onUnload();
  await flush();
});

test('child chooses alternative or keeps drawing, autoplay is not a replay', () => {
  require('../miniprogram/pages/draw/draw');
  const events = [];
  const page = {...options, data:{...options.data},
    setData(data) {Object.assign(this.data, data);},
    recordStudy(...args) {events.push(args);}, playVoice() {}};
  page.drawingId = 'art';
  page.data.candidates = [{}, {entag:'sun', chtag:'太阳', src:'card'}];
  page.chooseGuess({currentTarget:{dataset:{index:1}}});
  assert.equal(page.data.chineseContent, '太阳');
  assert.equal(events.length, 1);
  page.replayVoice();
  page.rejectGuess();
  page.replayVoice();
  assert.deepEqual(events.map(e => e[0]), ['confirm','replay','reject']);
  assert.ok(events.every(e => e[2] === 'art'));
  assert.equal(page.data.rejected, true);
});
