const { studyPage } = require('../../../utils/study-tracker');
const sound = require('../../../utils/playaudio');
studyPage('draw','作品星球',{
  data:{ items:[], loaded:false, cursor:0, previous:[] },
  onStudyReady() {
    if (!this.data.loaded || this.refreshOnReturn) this.loadPieces(0, []);
    this.refreshOnReturn = false;
  },
  loadPieces(cursor, previous) {
    if (this.data.busy) return;
    this.setData({busy:true, failed:false});
    const app = getApp().globalData;
    const fail = () => this.setData({busy:false, failed:true});
    this.query = wx.request({
      url:app.apiBaseUrl + '/sketch/gallery' + (cursor ? '?before='+cursor : ''),
      header:{'X-Study-Token':app.studyToken}, timeout:7000,
      success:res => {
        if (res.statusCode !== 200 || !res.data.items) return fail();
        this.setData({items:res.data.items, next:res.data.before, previous, cursor,
          busy:false, loaded:true, selected:null});
        wx.pageScrollTo({scrollTop:0,duration:0});
      }, fail
    });
  },
  onUnload() { if (this.query) this.query.abort(); },
  retry() { this.loadPieces(this.data.cursor,this.data.previous); },
  older() { this.loadPieces(this.data.next,this.data.previous.concat(this.data.cursor)); },
  newer() {
    const history = this.data.previous.slice();
    this.loadPieces(history.pop(),history);
  },
  open(e) {
    const selected = this.data.items[e.currentTarget.dataset.index];
    this.setData({selected});
    if (selected.cn) sound.speak(selected.cn);
    else this.sayHint('这是你的创作，想再画一次吗？');
  },
  listen() {
    const {cn,en,id} = this.data.selected;
    if (!cn) return;
    this.recordStudy('replay', cn + ' · ' + en,id);
    sound.speak(en ? [[cn,2],[en,5]] : cn);
  },
  stay() {},
  close() { sound.stopAudio(); this.setData({selected:null}); },
  draw() {
    const selected = this.data.selected;
    const app = getApp().globalData;
    this.refreshOnReturn = true;
    app.paintReference = selected ? { image:selected.image, id:selected.id } : null;
    wx.navigateTo({url:'/pages/draw/draw' + (selected ? '?reference=1' : '')});
  },
  count() {
    const piece = this.data.selected;
    getApp().globalData.countCard = {name:piece.cn || '我的画',src:piece.image};
    wx.navigateTo({url:'/pages/math/count/count'});
  },
});