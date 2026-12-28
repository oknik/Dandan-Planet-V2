const { studyPage } = require('../../../utils/study-tracker');
const {pictures} = require('../pictures');
const basis = require('../../../utils/basis');
studyPage('', '', {
  basis:basis('chinese'),
  selectTopic(e) {
    const selected = Number(e.currentTarget.dataset.index);
    this.setData({selected});
    this.sayHint(this.data.topics[selected].ask);
  },
  prompt(e) { this.sayHint(e.currentTarget.dataset.text); },
  data:{
    selected:0, pictures,
    sets:['easy','medium','hard'],
    topics:[
      ['🏡 我的家','爸妈爷奶家我你他','家里都有谁？找一个字，叫叫他吧。'],
      ['🌤 抬头看','日月天云太阳光影','今天窗外有什么？找一找它的名字。'],
      ['🌿 去郊游','花木水土田地牛马','假装去郊游，你一路看见了什么？'],
      ['🎨 找颜色','红橙黄绿青蓝白','选一个颜色，找找家里什么东西是这个颜色。'],
      ['🧸 捉迷藏','上下前后左右里外','把玩具藏起来，用一个字给我线索吧。'],
      ['🍊 尝一尝','酸甜苦辣咸','想想橘子的味道，做个表情让我猜。'],
      ['🖐 数一数','一二三四五六七八九十','选一个数，拍几下手给我听。']
    ].map(([title,chars,ask])=>({title,icon:title.split(" ")[0],chars:chars.split(''), cover:chars.split('').find(c => pictures[c]),ask}))
  }
});
