// Theme order is for browsing only. Every card is available from the start.
const groups = [
  ['我和身边的人',[
    ['family','🏡','家人','Family','Wave to your family.'],
    ['body','🖐','身体','Body','Touch your nose.'],
    ['feeling','😊','感受','Feelings','Show me a happy face.'],
    ['clothing','🧤','衣服','Clothes','Pretend to put on a coat.']
  ]],
  ['一起玩',[
    ['animals','🐱','动物','Animals','Move like a cat.'],
    ['toys','🧸','玩具','Toys','Pretend to roll a ball.'],
    ['color','🎨','颜色','Colours','Find something red.'],
    ['activity','💃','动作','Actions','Dance with me.'],
    ['shape','🔺','形状','Shapes','Draw a circle in the air.'],
    ['preposition','📦','方位','Position','Put your hand on your head.'],
    ['sports','🏀','运动','Sports','Pretend to swim.']
  ]],
  ['家里和户外',[
    ['food','🍞','食物','Food','Pretend to eat a cookie.'],
    ['vegetable','🥕','蔬菜','Vegetables','Find the carrot.'],
    ['transport','🚌','交通','Transport','Pretend to drive a bus.'],
    ['weather','⛅','天气','Weather','Look outside. Is it sunny?'],
    ['season','🍁','季节','Seasons','Show me how you feel in winter.']
  ]],
  ['日历和时钟',[
    ['day','📆','星期','Days','What day is it today?'],
    ['month','🗓','月份','Months','Find your birthday month.'],
    ['time','🕒','时间','Time','Make a clock with your arms.']
  ]]
].map(([title,rows])=>({title,items:rows.map(([theme,icon,name,label,game])=>({
  theme,icon,name,label,game
}))}));
module.exports = {groups};
