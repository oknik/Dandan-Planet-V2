const app = getApp();
const apiBaseUrl=getApp().globalData.apiBaseUrl;
const features = [
  {
    path: "Chinese/select/select",
    name: "语文童话镇",
    imageUrl: "https://pic.imgdb.cn/item/67349ebcd29ded1a8c9b8610.jpg",
  },
  {
    path: "math/select/select",
    name: "数学小达人",
    imageUrl: "https://pic.imgdb.cn/item/67349071d29ded1a8c8f8926.jpg"
  },
  {
    path: "English/select/select",
    name: "英语梦工厂",
    imageUrl: "https://pic.imgdb.cn/item/67349a3cd29ded1a8c9805dd.jpg"
  },
  {
    path: "read/select/select",
    name: "悦读绘本园",
    imageUrl: "https://pic.imgdb.cn/item/6734a0ccd29ded1a8c9d2211.jpg"
  },
  {
    path: "draw/draw",
    name: "我是小画家",
    imageUrl: "https://pic.imgdb.cn/item/67485ce5d0e0a243d4da5f78.jpg"
  },
  {
    path: "selfCenter/selfCenter",
    name: "家长中心",
    imageUrl: "https://pic.imgdb.cn/item/67388efbd29ded1a8cb0baa0.png"
  }
];
const { afterSync } = require('../../utils/study-tracker');
const activities = {
  draw: ['🎨','画一画','draw/draw','画好后，点猜一猜，让蛋蛋猜一猜。'],
  math: ['🍎','搬苹果','math/basket/basket','搬一搬苹果，答对一道题。'],
  reading: ['📚','听一页','read/select/select','打开一本书，点一页听一听。'],
  chinese: ['✍️','写一个字','Chinese/hanzi-learn/hanzi-learn?character=','点写字按钮，跟着笔画写一个字。'],
  english: ['🌤️','听英语','English/word-learning/word-learning?theme=','点一张图片，听听英文怎么说。'],
};
const guide = require('../../utils/guide');

Page({
  ...guide.actions,
  onShow() {
    guide.start(this);
    this.refreshToday();
  },
  async refreshToday() {
    const version = this.version = (this.version || 0) + 1;
    await afterSync();
    if (version !== this.version) return;
    const fail = () => {
      if (version === this.version) this.setData({ unavailable:true, cards:[] });
    };
    wx.request({
      url:apiBaseUrl + '/parent/today', timeout:6000,
      header:{'X-Study-Token': app.globalData.studyToken},
      success: res => {
        if (version !== this.version) return;
        if (res.statusCode === 401) return wx.reLaunch({url:'/pages/index/index'});
        const day = res.data && res.data.response;
        if (!day || !day.cards) return fail();
        const dayIndex = Math.floor(Date.parse(day.day+'T00:00:00Z')/86400000);
        const characters = '一二三人大小上下日月水火木土';
        const themes = ['weather','food','color','transport','clothing','sports','vegetable'];
        const cards = day.cards.map(({kind, done}) => {
          const [icon,name,path,tip] = activities[kind];
          const suffix = kind === 'chinese' ? encodeURIComponent(characters[dayIndex % characters.length])
            : kind === 'english' ? themes[dayIndex % themes.length] : '';
          return {icon,name,path:path+suffix,tip,kind,done};
        });
        this.setData({cards, unavailable:false});
        clearTimeout(this.rollover);
        const next = Date.parse(day.day + 'T00:00:00+08:00') + 86400000;
        this.rollover = setTimeout(() => this.refreshToday(), Math.max(60000, next-Date.now()+300));
      }, fail,
    });
  },
  listenTask(e) {
    this.sayHint(this.data.cards[e.currentTarget.dataset.index].tip);
  },
  leaveHome() {
    this.version++;
    clearTimeout(this.rollover);
    guide.stop(this);
  },
  onHide() { this.leaveHome(); },
  onUnload() { this.leaveHome(); },

  data: {
    guideGreeting: '今天想玩什么呀？点我听听吧！',
    cards: [],
    features:features.map((item,i) => ({...item, icon:['📖','🧮','🔤','📚','🎨','🏡'][i]})),
    userInfo: {},
  },
  
  onLoad() {
    this.setData({ userInfo: app.globalData.userInfo.getUserInfo() });
  },

  goToPage: function (e) {
    if (this.opening) return;
    this.opening = true;
    const path = e.currentTarget.dataset.path
    wx.navigateTo({
      url: `/pages/${path}`,
      complete: () => { this.opening = false; }
    });
  }
});
