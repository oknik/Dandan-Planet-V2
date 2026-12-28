const sound = require('../../utils/playaudio');
Page({
  onLoad() {
    const pause = getApp().globalData.pause || { message: '休息一下吧。' };
    this.setData(pause);
    this.listen();
  },
  listen() {
    sound.speak(this.data.retry ? '网络没连上，点圆箭头再试一次吧。' :
      this.data.message.includes('明天') ? '今天的探索完成啦。明天见！' : '先休息一下吧。等一会儿再回来。');
  },
  onHide() { sound.stopAudio(); },
  onUnload() { sound.stopAudio(); },
  home() { wx.reLaunch({url: '/pages/dashboard/dashboard'}); },
  parent() { wx.navigateTo({url:'/pages/selfCenter/selfCenter'}); },
  retryNow() {
    if (this.data.checking) return;
    this.setData({checking:true});
    const app = getApp().globalData;
    wx.request({ url:app.apiBaseUrl + '/parent/study-sync', method:'POST',
      header:{ 'X-Study-Token':app.studyToken }, data:{items:[]}, timeout:5000,
      success: res => {
        if (res.statusCode === 401) return wx.reLaunch({url:'/pages/index/index'});
        if (res.statusCode === 200) this.home();
        else this.listen();
      },
      fail: () => this.listen(), complete: () => this.setData({checking:false}) });
  }
});