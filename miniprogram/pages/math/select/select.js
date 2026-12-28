const { studyPage } = require('../../../utils/study-tracker');
const basis = require('../../../utils/basis');
studyPage('', '', {
  basis:basis('math'),
  data:{ games:[
    ['count','peach','数一数','每只小鸡点一次','count/count'],
    ['basket','rose','搬苹果','放进去或拿出来','basket/basket'],
    ['number','sky','认识数字','听听读音，试着写','number/number'],
    ['compare','mint','比大小','哪一边更多？','compare/compare'],
    ['sum','lilac','算一算','挑战加法和减法','caculate/caculate']
  ].map(([art,color,name,note,path])=>({art,color,name,note,path})) }
});
