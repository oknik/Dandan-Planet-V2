const sound = require('./playaudio');
const tips = {
  'dashboard/dashboard': ['今天想玩什么？点一张图就能出发。点蛋蛋再听一次。','想画画，找小画家。想听故事，找绘本园。'],
  'draw/gallery': ['点一幅自己的画，看看那天画了什么。','点喇叭听一听，也可以照着再画一次。'],
  'math/basket': ['把苹果拖到篮子里，或者点一下苹果。','看看亮着的苹果，点一下就能搬动它。'],
  'math/select': ['选一张图，认识数字，比大小，或者算一算。','点小鸡，试试一个一个数吧。'],
  'math/number': ['点一个数字，听听它怎么读。','试试点数字一。'],
  'math/detail': ['点数字听一听，再用手指写一写。','在下面的格子里，跟着数字慢慢写。'],
  'math/compare': ['比一比两边的数量，选一个符号，再点确认。','大嘴巴朝着多的一边，一样多就选两条横线。'],
  'math/caculate': ['选一个答案，再点确认。','加号就合起来数，减号就拿走一些。'],
  'Chinese/select': ['想听拼音，还是想写汉字？点一张图吧。','点上面学拼音，点下面写汉字。'],
  'Chinese/hanzi-select': ['点一个喜欢的字，或者点小喇叭玩找字游戏。','可以先点第一张。'],
  'Chinese/hanzi-page': ['选一个喜欢的字。','点一个方格，就能看它怎么写。'],
  'Chinese/hanzi-learn': ['点看笔顺，再点写一写，跟着画。','点左边看笔顺，点中间听读音，点右边动手写。'],
  'Chinese/pinyin': ['点一个拼音，跟着读一读。','试试点一下小嘴巴喜欢的音。'],
  'English/select': ['想学字母，还是听单词？','点上面学字母，点下面听单词。'],
  'English/letter-select': ['点一个喜欢的字母。','试试找到字母 A。'],
  'English/letter-detail': ['点字母听一听，再用手指写一写。','点图片还能听到单词哦。'],
  'English/word-select': ['选一张图，去听英文单词吧。','点喜欢的图片，就能打开单词卡。'],
  'English/word-learning': ['点图片听英文和中文。点黄色听英文，点蓝色听中文。','先点中间的图片，再跟着读一次。'],
  'read/select': ['选一本想听的书吧。','点一下书的封面，就能打开它。'],
  'read/detail': ['点一页听一听，滑动图片翻页。','试试点一下画面中间。'],
  'draw/draw': ['在白纸上画一画，画好后让我猜一猜。','选喜欢的颜色，画一画你想象的世界。'],
  'math/count': ['点一点每张图，数一数有几个。','每张图点一次，数完选下面的数字。'],
};
function hint(page, step) {
  const key = (page.route || '').split('/').slice(1,3).join('/');
  const d = page.data;
  if (d.candidates && d.candidates.length) return d.uncertain ? '蛋蛋没猜准。点最像的一张，或者接着画。' : '哪张图最像呀？点一点告诉我。';
  if (page.lastEntag) return '点小喇叭听英语，点数字数一数，也可以接着画。';
  if (d.solved) return '这一题完成啦！可以换一道题，也可以回去休息。';
  if (key === 'math/basket' && d.moves === d.num2) return page.mathHint(step || 1);
  if (step && page.mathHint) return page.mathHint(step);
  const list = tips[key] || ['点一点图片吧。'];
  return list[Math.min(step, list.length-1)];
}
function clear(page) {
  (page._idle || []).forEach(clearTimeout);
  page._idle = [];
}
function tell(page, text, mode='help') {
  if (!page._guiding) return;
  clearTimeout(page._bubble);
  page.setData({ guideText: text, guideMode: mode, guideGlow: mode === 'demo' });
  page._bubble = setTimeout(() => page.setData({ guideText:'', guideMode:'' }), 6200);
  sound.speak(text, () => {
    if (page._guiding) page.setData({ guideText:'声音没连上，点蛋蛋重试', guideMode:'retry' });
  }, page.voiceClips);
  page._lastGuide = text;
}
function reset(page) {
  clear(page);
  if (!page._guiding) return;
  if (page.data.guideGlow || page.data.guideText) page.setData({ guideGlow:false, guideText:'', guideMode:'' });
  const later = (ms, fn) => page._idle.push(setTimeout(() => {
    if (sound.busy() || page.isDrawing || page.isSubmitting) return reset(page);
    fn();
  }, ms));
  later(10000, () => page.setData({ guideGlow:true }));
  later(20000, () => tell(page, hint(page, 0)));
  later(35000, () => {
    tell(page, hint(page, 1), 'demo');
    if (page.showStrokes && !page._writing) page.showStrokes();
  });
  later(60000, () => page.setData({ guideMode:'sleep', guideGlow:false, guideText:'' }));
}
function start(page) {
  if (!page.route || !page.setData) return;
  page._guiding = true;
  reset(page);
  const user = getApp().globalData.userInfo;
  const key = 'intro:' + user.userPhone + ':' + page.route;
  if (!wx.getStorageSync(key)) {
    wx.setStorageSync(key, true);
    tell(page, hint(page, 0));
  }
}
function stop(page) {
  page._guiding = false;
  clear(page);
  clearTimeout(page._bubble);
  sound.stopAudio();
}
const actions = {
  imageFailed() {
    if (!this.data.retryImage) this.setData({retryImage:true});
  },
  retryPicture() {
    this.setData({retryImage:false, reloadImages:true}, () =>
      this.setData({reloadImages:false}));
  },
  askEgg() {
    this.assisted = true;
    const retry = this.data.guideMode === 'retry';
    reset(this);
    this._helpStep = retry ? this._helpStep : ((this._helpStep || 0) % 3) + 1;
    tell(this, retry ? this._lastGuide : hint(this, this._helpStep - 1), this._helpStep > 1 ? 'demo' : 'help');
    if (this._helpStep === 3 && this.showStrokes && !this._writing) this.showStrokes();
    if (this.noteActivity) this.noteActivity();
  },
  sayHint(text, mode) { tell(this, text, mode); },
  onExplore() {
    reset(this);
    this._helpStep = 0;
    if (this.noteActivity) this.noteActivity();
  },
};
module.exports = { start, stop, reset, actions, tell, hint };
