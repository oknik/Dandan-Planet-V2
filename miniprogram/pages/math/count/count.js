const pace = require('../pace');
const { studyPage } = require('../../../utils/study-tracker');
studyPage('math', '看图数数', {
  data: { choices:[1,2,3,4,5] },
  onLoad() {
    const card = getApp().globalData.countCard || {name:'小鸡'};
    getApp().globalData.countCard = null;
    this.setData({card});
    this.again();
  },
  easier:pace.easier,
  chooseRange:pace.chooseRange,
  onNext() { this.again(); },
  again() {
    const max = pace.begin(this,'count');
    const size = pace.integers(max);
    this.setData({choices:[1,2,3,4,5].slice(0,max)});
    this.setData({ marks: Array(size).fill(0), total:0, misses:0, solved:false });
  },
  mark(e) {
    const i = e.currentTarget.dataset.i;
    if (this.data.marks[i] || this.data.solved) return;
    const total = this.data.total+1;
    this.setData({ ['marks['+i+']']:total, total });
    if (total === this.data.marks.length) {
      this.recordStudy('count_tap',this.data.card.name+' · '+total+' 个');
      this.sayHint(total+'。都点到了！一共有几个？可以说出来，也可以选数字。');
    } else this.sayHint(String(total));
  },
  answer(e) {
    if (this.data.solved) return;
    if (Number(e.currentTarget.dataset.n) === this.data.marks.length) {
      pace.complete(this,'看图数数 · ' + this.data.marks.length);
      this.setData({ solved:true });
      this.sayHint('数对啦！点返回回到上一页，或者再来一次。','good');
    } else {
      pace.miss(this);
      const misses = this.data.misses + 1;
      this.setData({ misses });
      this.sayHint(this.mathHint(misses), 'demo');
    }
  },
  mathHint(n) {
    if (n === 1) return '点一下每一张图，再数一次吧。';
    if (n === 2) return '数过的图会有数字。找找还没数过的。';
    return '跟我数，' + this.data.marks.map((_,i)=>i+1).join('，') + '。选最后一个数。';
  },
});
