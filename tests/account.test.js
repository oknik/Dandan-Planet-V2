const test = require('node:test');
const assert = require('node:assert/strict');
const app = {globalData:{apiBaseUrl:'http://test'}};
global.getApp = () => app;
let definition, requests, moves;
global.Page = obj => { definition = obj; };
global.wx = {
  getStorageSync() {},
  showToast(o) { wx.toast = o.title; },
  request(o) { requests.push(o); },
  navigateTo: o => moves.push(['navigateTo', o.url]),
  redirectTo: o => moves.push(['redirectTo', o.url]),
  navigateBack: () => moves.push(['navigateBack']),
};
const definitions = {};
function load(path) {
  requests = [];
  moves = [];
  wx.toast = '';
  if (!definitions[path]) {
    require('../miniprogram/pages/' + path);
    definitions[path] = definition;
  }
  const page = definitions[path];
  return {...page, data:structuredClone(page.data), setData(obj) { Object.assign(this.data, obj); }};
}
const rules = {version:'v9', sections:[{title:'目的', body:'学习'}]};
const consentUrl = '/pages/login/consent/consent';

test('register entry opens the child information rules first', () => {
  load('index/index').onRegister();
  assert.deepEqual(moves, [['navigateTo', consentUrl]]);
  assert.ok(require('../miniprogram/app.json').pages.includes(consentUrl.slice(1)));
});

test('guardian can agree only after the rules are shown', () => {
  const page = load('login/consent/consent');
  page.onLoad();
  page.agree();
  assert.deepEqual(moves, []);
  requests[0].success({statusCode:200, data:{response:rules}});
  assert.deepEqual(page.data.sections, rules.sections);
  page.agree();
  assert.deepEqual(moves, [['redirectTo', '/pages/login/register/register?consent=v9']]);
});

test('declining returns to login without registering', () => {
  const page = load('login/consent/consent');
  page.onLoad();
  requests[0].success({statusCode:200, data:{response:rules}});
  page.decline();
  assert.deepEqual(moves, [['navigateBack']]);
  assert.equal(requests.length, 1);
});

test('rules that fail to load can be retried', () => {
  const page = load('login/consent/consent');
  page.onLoad();
  requests[0].fail();
  assert.equal(page.data.failed, true);
  page.load();
  requests[1].success({statusCode:200, data:{response:rules}});
  assert.equal(page.data.failed, false);
  assert.equal(page.data.version, 'v9');
});

test('register form needs consent and submits its version', () => {
  let page = load('login/register/register');
  page.onLoad({});
  assert.deepEqual(moves, [['redirectTo', consentUrl]]);
  page = load('login/register/register');
  page.onLoad({consent:'v9'});
  assert.deepEqual(moves, []);
  page.setData({userName:'睿睿', password:'secret1', gender:'male', userPhone:'13800000001', code:'123456', verificationCode:'123456'});
  page.formSubmit();
  assert.equal(requests[0].data.consent_version, 'v9');
});

test('password reset sends the code and explains a refusal', () => {
  const page = load('login/retrieve/retrieve');
  page.setData({userPhone:'13800000001', password:'changed1', code:'123456'});
  page.formSubmit();
  assert.equal(requests.length, 1);
  assert.equal(requests[0].data.code, '123456');
  requests[0].success({statusCode:400, data:{response:{message:'Verification code expired'}}});
  assert.equal(wx.toast, '验证码已过期，请重新获取');
});

test('registration can be submitted without a gender', () => {
  const page = load('login/register/register');
  page.onLoad({consent:'v9'});
  page.setData({userName:'睿睿', password:'secret1', userPhone:'13800000001', code:'123456', verificationCode:'123456'});
  page.updateButtonState();
  assert.equal(page.data.disabled, false);
  page.formSubmit();
  assert.equal(requests[0].data.gender, '');
});

test('too many failures are explained to the parent', () => {
  const page = load('login/retrieve/retrieve');
  page.formSubmit();
  requests[0].success({statusCode:429, data:{response:{message:'Too many attempts'}}});
  assert.equal(wx.toast, '连续输错 5 次，请 10 分钟后再试');
});

test('parent centre shows and saves an unset gender', () => {
  const page = load('selfCenter/selfCenter');
  const shown = () => page.data.genderOptions[page.data.genderIndex];
  page.showGender('');
  assert.equal(shown(), '未填写');
  page.showGender('female');
  assert.equal(shown(), '女孩');
  page.onGenderChange({detail:{value:String(page.data.genderOptions.indexOf('男孩'))}});
  assert.equal(page.data['profile.child_gender'], 'male');
  page.onGenderChange({detail:{value:'0'}});
  assert.equal(page.data['profile.child_gender'], '');
});
