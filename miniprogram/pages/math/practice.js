const pace = require('./pace');
function expected({num1:a,num2:b,operator:op}) {
  if (op) return op === '+' ? a+b : a-b;
  return a > b ? 'big' : a < b ? 'small' : 'same';
}

const practice = {
  easier:pace.easier,
  chooseRange:pace.chooseRange,
  mathHint(level) {
    const {num1:a, num2:b, operator:op} = this.data;
    const answer = expected(this.data);
    if (!op) {
      if (level === 1) return '再看看西瓜，哪一边更多呢？';
      if (level === 2) return '左边有' + a + '块，右边有' + b + '块。大嘴巴朝着多的一边。';
      return { big:'左边多，选开口朝左的符号。', small:'右边多，选开口朝右的符号。', same:'两边一样多，选两条横线。' }[answer];
    }
    const add = op === '+';
    if (level === 1) return add ? '加号要把两边合起来数。' : '减号要从左边拿走一些。';
    const prompt = '先放' + a + '块西瓜，' + (add ? '再加' : '拿走') + b + '块，';
    return prompt + (level === 2 ? '现在有几块？' : '现在是' + answer + '块，点亮起来的数字吧。');
  },
  onConfirm() {
    const {operator, result, choice, misses=0, solved} = this.data;
    if (solved || Date.now() < this.nextCheck) return;
    const selected = operator ? result : choice;
    if (selected == null || selected === '') return this.sayHint(operator ? '先点一个数字吧。' : '先点一个符号吧。');
    this.nextCheck = Date.now() + 650;
    const answer = expected(this.data);
    if (selected === answer) {
      const sign = operator || {big:'>',same:'=',small:'<'}[answer];
      pace.complete(this, this.data.num1 + sign + this.data.num2 + (operator ? '=' + answer : ''));
      this.setData({ solved:true, showRightImage:true, suggested:null });
      this.sayHint('答对啦！点下一题再试一个吧。', 'good');
      this.reward = setTimeout(() => this.setData({ showRightImage:false }), 1300);
    } else {
      pace.miss(this);
      this.setData({ misses:misses+1, suggested:misses >= 2 ? answer : null });
      this.sayHint(this.mathHint(misses+1), 'demo');
    }
  },
  onUnload() { clearTimeout(this.reward); },
  resetPractice() {
    clearTimeout(this.reward);
    this.nextCheck = 0;
    this.setData({ misses:0, suggested:null, solved:false, showRightImage:false });
  },
};
module.exports = { practice, expected };
