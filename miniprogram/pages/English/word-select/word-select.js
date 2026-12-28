const { studyPage } = require('../../../utils/study-tracker');
const basis = require('../../../utils/basis');
studyPage('', '', {
  basis:basis('english'),
  chooseShelf(e) {
    const selected = Number(e.currentTarget.dataset.index);
    this.setData({selected});
    this.sayHint(this.data.groups[selected].title);
  },
  data:{
    selected:0, tabs:[{'icon': '👪', 'name': '身边'}, {'icon': '🧸', 'name': '玩耍'}, {'icon': '🏡', 'name': '生活'}, {'icon': '⏰', 'name': '时间'}],
     groups:require('../topics').groups }
});
