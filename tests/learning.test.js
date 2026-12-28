const test = require('node:test');
const assert = require('node:assert/strict');
const store = new Map();
const app = {globalData:{userInfo:{userPhone:'test'},apiBaseUrl:'http://test'}};
global.getApp = ()=>app;
global.wx = {
  getStorageSync:k=>store.get(k),
  setStorageSync:(k,v)=>store.set(k,v),
};
let definition;
global.Page = obj=>{ definition=obj; };
const definitions = new Map();
function load(path) {
  if (!definitions.has(path)) {
    require('../miniprogram/pages/'+path);
    definitions.set(path,definition);
  }
  const options = definitions.get(path);
  return {...options,data:structuredClone(options.data),setData(obj){Object.assign(this.data,obj);}};
}
test('学汉字 opens the registered character selection page',t=>{
  const page = load('Chinese/select/select');
  const navigateTo = t.mock.fn();
  const previous = wx.navigateTo;
  t.after(()=>{ wx.navigateTo = previous; });
  wx.navigateTo = navigateTo;
  page.onHanzi();
  const url = '/pages/Chinese/hanzi-select/hanzi-select';
  assert.equal(navigateTo.mock.calls[0].arguments[0].url,url);
  assert.ok(require('../miniprogram/app.json').subPackages.some(pkg =>
    pkg.pages.some(path => '/' + pkg.root + '/' + path === url)));
});
test('all themed characters have local stroke data',()=>{
  const chars = require('../miniprogram/utils/hanzi-char-data');
  const page = load('Chinese/hanzi-select/hanzi-select');
  assert.equal(page.data.sets.length,3);
  for (const topic of page.data.topics) for (const c of topic.chars) assert.ok(chars[c],c);
});
test('every topic opens, includes a listening activity and keeps its own bookmark',()=>{
  const groups = require('../miniprogram/pages/English/topics').groups;
  const page = load('English/word-learning/word-learning');
  const topics = groups.flatMap(g=>g.items);
  assert.equal(new Set(topics.map(t=>t.theme)).size,19);
  let n = 0;
  for (const {theme} of topics) {
    page.onLoad({theme});
    assert.equal(page.data.theme,theme);
    assert.ok(page.data.topic.game);
    for (const w of page.data.words) {
      assert.ok(w.word && w.cn && w.wordUrl,theme);
      assert.ok(require('node:fs').existsSync(require('node:path').join(__dirname,'..','miniprogram',w.wordUrl)),w.word);
    }
    n+=page.data.words.length;
    page.nextPage();
    page.onLoad({theme});
    assert.equal(page.data.currentPage,2);
  }
  assert.equal(n,113);
});
test('Bilingual books open with existing bookmarks',()=>{
  const exists = url => {
    const root = url.startsWith('/static/') ? 'backend' : 'miniprogram';
    return require('node:fs').existsSync(require('node:path').join(__dirname, '..', root, url));
  };
  const shelf=load('read/select/select');
  const reader=load('read/detail/detail');
  const books=shelf.data.shelves.flatMap(s=>s.books);
  assert.equal(books.length,8);
  assert.equal(new Set(books.map(b=>b.id)).size,books.length);
  for (const book of books) {
    const id=String(book.id);
    store.set('book:test:'+id,'sheet-2');
    reader.onLoad({id});
    assert.equal(reader.data.index,1);
    assert.equal(reader.data.bookName,book.name);
    reader.data.pages.forEach((page,i)=>{
      assert.equal(page.id,i+1);
      assert.ok(page.line && page.zh && page.url.startsWith(app.globalData.apiBaseUrl));
      for (const path of [book.url,page.url.slice(app.globalData.apiBaseUrl.length),page.audio,page.mandarin,reader.titleAudio]) {
        assert.ok(exists(path),path);
      }
    });
    reader.flip({currentTarget:{dataset:{step:1}}});
    reader.onLoad({id});
    assert.equal(reader.data.index,2);
  }
});
test('a new learner can choose ten without a streak',()=>{
  const pace=require('../miniprogram/pages/math/pace');
  wx.showActionSheet=({success})=>success({tapIndex:2});
  const page={onNext(){this.max=pace.begin(this,'calculate');}};
  page.onNext();
  pace.chooseRange.call(page);
  assert.equal(page.max,10);
});
test('drawing results use bundled illustrations and preserve the selected picture', () => {
  const fs = require('node:fs');
  const path = require('node:path');
  const page = load('draw/draw');
  page.recordStudy = () => {};
  page.playVoice = () => {};
  const files = fs.readdirSync(path.join(__dirname, '../miniprogram/pages/draw/cards')).filter(f => f.endsWith('.jpg'));
  assert.equal(files.length, 100);
  const cards = files.map(file => ({entag:file.slice(0,-4).replaceAll('_',' '), chtag:'图', image_path:'/uploads/cards/test.png'}));
  page.showCards(cards, false);
  assert.deepEqual(page.data.candidates.map(c => c.src), files.map(f => '/pages/draw/cards/'+f));
  const index = files.indexOf('face.jpg');
  page.chooseGuess({currentTarget:{dataset:{index}}});
  assert.equal(page.data.questionUrl, '/pages/draw/cards/face.jpg');
  page.resetGuess();
  for (const key of ['drawUrl','submitUrl','clearUrl','questionUrl']) {
    assert.ok(fs.existsSync(path.join(__dirname,'..','miniprogram',page.data[key])));
  }
});

test('old and new draft strokes restore ink and eraser separately',()=>{
  const page=load('draw/draw');
  const inks=[];
  page.ctx={fillRect(){},beginPath(){},moveTo(){},lineTo(){},stroke(){inks.push(this.strokeStyle);}};
  page.strokes=[false,'#cb354a',true].map(x=>[x,1,2,3,4]);
  page.repaint();
  assert.deepEqual(inks,['#000000','#cb354a','#FFFFFF']);
});

test('all pinyin taps use bundled clips, even when replayed offline', () => {
  const fs = require('node:fs');
  const path = require('node:path');
  const page = load('Chinese/pinyin/pinyin');
  const played = [];
  page.recordStudy = () => {};
  wx.createInnerAudioContext = () => ({
    onError() {}, onEnded() {}, destroy() {},
    play() { played.push(this.src); }
  });
  const cards = page.data.groups.flatMap(g => g.items);
  for (const {key} of cards) {
    page.playAudio({currentTarget:{dataset:{text:key}}});
    const url = played.at(-1);
    assert.match(url, /^\/pages\/Chinese\/pinyin\/sounds\//);
    assert.ok(fs.statSync(path.join(__dirname, '..','miniprogram', url)).size > 1000);
  }
  assert.equal(new Set(played).size,47);
  page.playAudio({currentTarget:{dataset:{text:'er'}}});
  assert.match(played.at(-1), /yunmu\/er.mp3$/);
  require('../miniprogram/utils/playaudio').stopAudio();
  delete wx.createInnerAudioContext;
});

test('every character book has two populated pages and local pictures exist', () => {
  const page = load('Chinese/hanzi-page/hanzi-page');
  page.setData = function(data, done) { Object.assign(this.data,data); if (done) done(); };
  for (const level of ['easy','medium','hard']) {
    page.data.currentPage = 1;
    page.onLoad({level});
    assert.equal(page.data.currentCharacters.length,25);
    page.nextPage();
    assert.equal(page.data.currentCharacters.length,25);
    page.prevPage();
    assert.equal(page.data.currentPage,1);
  }
  const {pictures, examples} = require('../miniprogram/pages/Chinese/pictures');
  for (const [key,url] of Object.entries(pictures)) {
    assert.ok(examples[key]);
    assert.ok(require('node:fs').existsSync(require('node:path').join(__dirname,'..','miniprogram',url)));
  }
});


test('personal shelf groups all Little Fox books and keeps series and bookmarks separate',()=>{
  const oldOrigin=app.globalData.apiBaseUrl;
  const oldRequest=wx.request;
  try {
    for (const host of ['127.0.0.1','localhost','100.81.85.174','198.18.0.1']) {
      app.globalData.apiBaseUrl='http://'+host+':8000/';
      const books=require('../miniprogram/pages/read/fox').catalog();
      assert.equal(books.length,11);
      assert.equal(books[0].url,app.globalData.apiBaseUrl+'personal-books/C0006725/p-01.jpg');
    }
    app.globalData.apiBaseUrl='http://127.0.0.1:8000';
    const shelf=load('read/select/select');
    shelf.onLoad();
    assert.deepEqual(shelf.data.shelves.map(s=>s.title),['双语','Little Fox']);
    assert.equal(shelf.data.shelves[shelf.data.selected].title,'Little Fox');
    assert.equal(shelf.importBook,undefined);
    assert.deepEqual(shelf.data.groups.map(g=>g.books.length),[4,3,4]);
    const books=shelf.data.groups.flatMap(g=>g.books);
    assert.equal(new Set(books.map(b=>b.id)).size,11);
    for(const [index,group] of shelf.data.groups.entries()){
      shelf.chooseSeries({currentTarget:{dataset:{index}}});
      assert.equal(shelf.data.seriesIndex,index);
      for(const book of group.books){
        const reader=load('read/detail/detail');
        wx.request=({url,success})=>{
          assert.equal(url,book.url.replace('p-01.jpg','lines.json'));
          success({statusCode:200,data:Array(book.count).fill('line')});
        };
        store.set('book:test:'+book.id,'sheet-2');
        reader.onLoad({id:String(book.id)});
        assert.equal(reader.data.index,1);
        assert.equal(reader.data.series,group.title);
        assert.equal(reader.data.pages.length,book.count);
        assert.equal(reader.data.pages[0].line,'line');
        assert.equal(reader.data.pages.at(-1).url,book.url.replace('01.jpg',String(book.count+1).padStart(2,'0')+'.jpg'));
      }
    }
  } finally {app.globalData.apiBaseUrl=oldOrigin;wx.request=oldRequest;}
});

test('parent footprints show newest five first, handle partial pages and clear on lock', () => {
  const page = load('selfCenter/selfCenter');
  page.data.verified = true;
  page.footprints = Array.from({length:12}, (_,i) => ({id:12-i}));
  const turn = step => page.turnEvents({currentTarget:{dataset:{step}}});
  page.showEvents(1);
  assert.deepEqual(page.data.events.map(e=>e.id),[12,11,10,9,8]);
  assert.equal(page.data.eventPages,3);
  turn(1);
  assert.equal(page.data.events[0].id,7);
  turn(1);
  turn(1);
  assert.deepEqual(page.data.events.map(e=>e.id),[2,1]);
  turn(-1);
  assert.equal(page.data.eventPage,2);
  page.loadChallenge = () => {};
  page.lockParentCenter();
  turn(1);
  assert.equal(page.data.events.length,0);
  assert.equal(page.footprints.length,0);
});

test('every non-root page uses the shared back control exactly once', () => {
  const fs = require('node:fs');
  const config = require('../miniprogram/app.json');
  const roots = ['pages/index/index','pages/dashboard/dashboard','pages/rest/rest'];
  const routes = config.pages.concat(config.subPackages.flatMap(g=>g.pages.map(p=>g.root+'/'+p)));
  for (const route of routes.filter(r=>!roots.includes(r))) {
    const xml = fs.readFileSync(require('node:path').join(__dirname,'..','miniprogram',route+'.wxml'),'utf8');
    assert.equal((xml.match(/<navigation-bar\b/g)||[]).length,1,route);
    assert.equal(require('../miniprogram/'+route+'.json').usingComponents['navigation-bar'],'/components/navigation-bar/navigation-bar');
  }
});

test('study logs and footprints turn independently and both clear on lock', () => {
  const page = load('selfCenter/selfCenter');
  page.data.verified = true;
  page.footprints = Array.from({length:10}, (_, id) => ({id}));
  page.studyLogs = Array.from({length:11}, (_, id) => ({id:11-id}));
  page.showEvents(2);
  const turn = step => page.turnLogs({currentTarget:{dataset:{step}}});
  turn(-1);
  assert.equal(page.data.logPage,1);
  assert.equal(page.data.logPages,3);
  assert.deepEqual(page.data.logs.map(r=>r.id),[11,10,9,8,7]);
  turn(1);
  turn(1);
  turn(1);
  assert.deepEqual(page.data.logs.map(r=>r.id),[1]);
  assert.equal(page.data.eventPage,2);
  page.loadChallenge = () => {};
  page.lockParentCenter();
  assert.deepEqual(page.studyLogs,[]);
  assert.deepEqual(page.data.logs,[]);
});

test('tap picture to hear both languages or repeat just one', () => {
  const page = load('English/word-learning/word-learning');
  const sound = require('../miniprogram/utils/playaudio');
  const original = sound.speak;
  const played = [];
  sound.speak = parts => played.push(parts);
  try {
    page.recordStudy = () => {};
    page.data.currentWord = {word:'cat',cn:'猫'};
    for (const lang of [undefined,'en','zh']) page.playAudio({currentTarget:{dataset:{lang}}});
    assert.deepEqual(played,[[['cat',5],['猫',2]],[['cat',5]],[['猫',2]]]);
  } finally { sound.speak = original; }
});

test('bilingual books play matching recordings after turning the page', () => {
  const reader = load('read/detail/detail');
  const sound = require('../miniprogram/utils/playaudio');
  const original = sound.audioPlayer;
  const played = [];
  sound.audioPlayer = url => played.push(url);
  try {
    reader.recordStudy = () => {};
    store.delete('book:test:1327');
    reader.onLoad({id:'1327'});
    reader.playAudio();
    reader.flip({currentTarget:{dataset:{step:1}}});
    reader.toggleChinese();
    assert.equal(reader.data.showChinese,true);
    reader.playChinese();
    reader.playAudio();
    assert.deepEqual(played,['2-en','3-zh','3-en'].map(name=>'/static/child/read/world/0327/'+name+'.mp3'));
  } finally { sound.audioPlayer = original; }
});

test('removed English book links cannot reopen the old reader',()=>{
  const oldBack=wx.navigateBack;
  let returned=0;
  try {
    wx.navigateBack=()=>returned++;
    for (const id of ['3','4']) load('read/detail/detail').onLoad({id});
    assert.equal(returned,2);
  } finally {wx.navigateBack=oldBack;}
});

test('device loads Little Fox covers, pages and lines after study login',()=>{
  const old={...app.globalData}, oldWx=global.wx;
  try {
    app.globalData.apiBaseUrl='http://100.81.85.174:8000';
    app.globalData.studyToken='test-ticket';
    const urls=[];
    global.wx={...oldWx,downloadFile(opts){
      assert.equal(opts.header['X-Study-Token'],'test-ticket');
      urls.push(opts.url);
      opts.success({statusCode:200,tempFilePath:'wxfile://page'});
    },request(opts){
      assert.equal(opts.header['X-Study-Token'],'test-ticket');
      opts.success({statusCode:200,data:Array(8).fill('text')});
    }};
    const shelf=load('read/select/select');
    shelf.onLoad();
    shelf.onStudyReady();
    assert.equal(shelf.data.shelves[shelf.data.selected].title,'Little Fox');
    assert.equal(urls.length,3);
    const detail=load('read/detail/detail');
    detail.onLoad({id:2101});
    detail.loadEpisode();
    assert.equal(detail.data.pages[0].line,'text');
    assert.ok(urls.some(u=>u.endsWith('/C0005738/p-02.jpg')));
  } finally {app.globalData=old;global.wx=oldWx;}
});
