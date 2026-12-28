const { studyPage } = require('../../../utils/study-tracker.js');
studyPage('', '', {
  onPinyin(){
    wx.navigateTo({
      url: '/pages/Chinese/pinyin/pinyin'
    });
  },
  onHanzi(){
    wx.navigateTo({
      url: '/pages/Chinese/hanzi-select/hanzi-select'
    });
  },
})
