// Per child and skill. One question may affect the difficulty at most once.
function key(skill) {
  const user = getApp().globalData.userInfo;
  return user && 'math-pace-v1:' + user.userPhone + ':' + skill;
}
function read(skill) {
  const id = key(skill);
  return (id && wx.getStorageSync(id)) || {stage:0, streak:0};
}
function step(state, outcome) {
  if (outcome === 'easier') return {stage:Math.max(0,state.stage-1),streak:0};
  const streak = outcome === 'solo' ? state.streak+1 : 0;
  if (streak >= 3) return {stage:Math.min(2,state.stage+1),streak:0};
  return {stage:state.stage,streak};
}
function save(skill, outcome) {
  const id = key(skill);
  if (id) wx.setStorageSync(id,step(read(skill),outcome));
}
function ranges(skill) { return skill === 'count' ? [3,4,5] : [3,5,10]; }
function begin(page, skill) {
  page.skill = skill;
  page.assisted = false;
  page.adjusted = false;
  return ranges(skill)[read(skill).stage];
}
function miss(page) {
  if (page.adjusted || !page.skill) return;
  if (!page.data.misses) save(page.skill,'retry');
  else {
    save(page.skill,'easier');
    page.adjusted = true;
  }
}
function complete(page, name) {
  if (!page.skill) return;
  if (!page.adjusted) save(page.skill,page.assisted || page.data.misses ? 'guided' : 'solo');
  page.adjusted = true;
  page.recordStudy('math_done',name);
}
function chooseRange() {
  const skill = this.skill;
  const limits = ranges(skill);
  wx.showActionSheet({
    itemList:limits.map(n=>n+' 以内'),
    success:({tapIndex})=>{
      const id = key(skill);
      if (!id || this.skill!==skill) return;
      wx.setStorageSync(id,{stage:tapIndex,streak:0});
      this.onNext();
    }
  });
}
function easier() {
  save(this.skill,'easier');
  this.onNext();
}
function integers(size) { return Math.floor(Math.random()*size)+1; }
function problem(limit, operator) {
  const a = integers(operator === '+' ? limit-1 : limit);
  return {num1:a, num2:integers(operator === '+' ? limit-a : a), operator};
}
module.exports = {chooseRange,begin,step,miss,complete,easier,integers,problem};
