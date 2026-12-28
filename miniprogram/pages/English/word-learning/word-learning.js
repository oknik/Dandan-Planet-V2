const clips = require('../sounds');
const { studyPage } = require('../../../utils/study-tracker');
const sound = require('../../../utils/playaudio');
const { groups } = require('../topics');
const vocabulary = require('../vocabulary');

studyPage('english', '单词跟读', {
  data: { currentPage:1, totalPages:1, words:[] },

  onLoad({theme}) {
    const group = groups.find(g => g.items.some(t => t.theme === theme));
    if (!group) return wx.navigateBack();
    const topic = group.items.find(t => t.theme === theme);
    const words = vocabulary[theme].map(([word,cn,art]) => ({
      word, cn, wordUrl:'/pages/English/cards/' + art + '.svg'
    }));
    this.bookmark = 'word:' + getApp().globalData.userInfo.userPhone + ':' + theme;
    const saved = Number(wx.getStorageSync(this.bookmark));
    const currentPage = Number.isInteger(saved) && saved > 0 && saved <= words.length ? saved : 1;
    this.setData({theme,topic,words,currentPage,totalPages:words.length,currentWord:words[currentPage-1]});
  },

  move(step) {
    const {words,currentPage} = this.data;
    const next = currentPage + step;
    if (next < 1 || next > words.length) return;
    sound.stopAudio();
    wx.setStorageSync(this.bookmark,next);
    this.setData({currentPage:next,currentWord:words[next-1],retryImage:false});
  },
  nextPage() { this.move(1); },
  prevPage() { this.move(-1); },
  touchStart(e) { this.startX = e.changedTouches[0].pageX; },
  touchEnd(e) {
    const dx = e.changedTouches[0].pageX - this.startX;
    if (Math.abs(dx)>50) this.move(dx<0 ? 1 : -1);
  },

  playAudio(e) {
    const {word,cn} = this.data.currentWord;
    const lang = e && e.currentTarget.dataset.lang;
    const english = [word,5], chinese = [cn,2];
    this.recordStudy('replay',lang === 'zh' ? cn : word);
    sound.speak(lang === 'en' ? [english] : lang === 'zh' ? [chinese] : [english,chinese], undefined, clips);
  },
  playGame() {
    const text = this.data.topic.game;
    this.recordStudy('replay',text);
    sound.speak([[text,5]]);
  }
});
