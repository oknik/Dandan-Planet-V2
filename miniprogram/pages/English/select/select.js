const { studyPage } = require('../../../utils/study-tracker.js');
studyPage('', '', {
  onLetter(){
    wx.navigateTo({
        url: '/pages/English/letter-select/letter-select'
      });
  },

  onWord(){
    wx.navigateTo({
      url: '/pages/English/word-select/word-select'
    });
  },

  

})
