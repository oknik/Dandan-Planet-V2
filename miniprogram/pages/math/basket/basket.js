const { studyPage } = require('../../../utils/study-tracker');
const pace = require('../pace');
const { audioPlayer } = require('../../../utils/playaudio');

studyPage('math','搬苹果',{
  data:{ operator:'+', moves:0, apples:[], digits:[] },
  onLoad() { this.onNext(); },
  onStudyReady() { this.instruct(); },
  instruct() {
    const {operator,num1,num2} = this.data;
    this.sayHint('篮子里有' + num1 + '个苹果，' +
      (operator === '+' ? '再放进' : '请拿出') + num2 + '个。拖一拖，也可以点一下苹果。');
  },
  toggleEquation() { this.setData({showEquation:!this.data.showEquation}); },
  switchMode(e) {
    this.setData({operator:e.currentTarget.dataset.op});
    this.onNext();
  },
  easier:pace.easier,
  chooseRange:pace.chooseRange,
  onNext() {
    this.cancelDrag();
    const op = this.data.operator;
    const max = pace.begin(this,op === '+' ? 'basket-add' : 'basket-sub');
    const {num1,num2} = pace.problem(max,op);
    const adding = op === '+';
    const apples = Array.from({length:adding ? num1+num2 : num1},(_,id)=>({
      id, inside:id < num1, moved:false,
    }));
    this.setData({num1,num2,apples,adding,moves:0,solved:false,misses:0,wrong:null,
      answer:adding ? num1+num2 : num1-num2,
      digits:Array.from({length:max+1},(_,i)=>i)});
    if (this._guiding) this.instruct();
  },
  measure() {
    wx.createSelectorQuery().in(this).select('#destination').boundingClientRect(rect => {
      this.destination = rect;
    }).exec();
  },
  start(e) {
    const t = e.touches[0];
    if (this.drag || !t || this.data.solved || this.data.moves === this.data.num2) return;
    this.destination = null;
    this.measure();
    this.drag = {id:Number(e.currentTarget.dataset.id), x:t.clientX, y:t.clientY};
  },
  move(e) {
    if (!this.drag) return;
    const t = e.touches[0];
    if (!t) return;
    if (Math.hypot(t.clientX-this.drag.x,t.clientY-this.drag.y)>9) this.drag.moved=true;
    if (this.drag.moved) this.setData({floating:{id:this.drag.id,x:t.clientX,y:t.clientY}});
  },
  end(e) {
    if (!this.drag) return;
    const t = e.changedTouches[0];
    const {id,moved,x,y} = this.drag;
    const box = this.destination;
    this.cancelDrag();
    if (!t) return;
    const tap = !moved && Math.hypot(t.clientX-x,t.clientY-y)<=9;
    if (tap || (box && t.clientX>=box.left-12 && t.clientX<=box.right+12 &&
        t.clientY>=box.top-12 && t.clientY<=box.bottom+12)) this.transfer(id);
    else this.sayHint('把苹果拖到下面，或者轻轻点它。','demo');
  },
  cancelDrag() { this.drag=null; this.setData({floating:null}); },
  onHide() { this.cancelDrag(); },
  transfer(id) {
    const {apples,moves,num2,adding} = this.data;
    const apple = apples[id];
    if (!apple || apple.moved || apple.inside === adding || moves>=num2) return;
    const updated = apples.map(a=>a.id===id ? {...a,moved:true,inside:adding} : a);
    this.setData({apples:updated, moves:moves+1});
    if (moves+1===num2) this.sayHint('搬好啦。数数篮子里现在有几个？');
    else audioPlayer('/pages/math/sounds/number/'+(moves+1)+'.mp3');
  },
  mathHint(level) {
    const {moves,num2,num1,answer,adding} = this.data;
    if (moves<num2) return '还要' + (adding?'放进去':'拿出来') + (num2-moves) + '个。点上面的苹果吧。';
    if (level===1) return '只数篮子里的苹果，空篮子就选零。';
    return '原来有'+num1+'个，'+(adding?'放进去':'拿出来')+num2+'个，'+
      (level===2?'现在有几个？':'现在有'+answer+'个。');
  },
  answerTap(e) {
    const {solved,answer,num1,num2,operator,misses,moves} = this.data;
    if (solved || moves !== num2) return;
    const choice = Number(e.currentTarget.dataset.value);
    if (choice===answer) {
      const equation = num1+operator+num2+'='+answer;
      pace.complete(this,'搬苹果 · '+equation);
      this.setData({solved:true,wrong:null,showEquation:true});
      this.sayHint('数对啦！'+num1+(operator==='+'?'加':'减')+num2+'等于'+answer,'good');
    } else {
      pace.miss(this);
      this.setData({misses:misses+1,wrong:choice});
      this.sayHint(this.mathHint(misses+1),'demo');
    }
  }
});
