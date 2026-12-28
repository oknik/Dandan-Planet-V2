const notes = {
  chinese:'语言 · 阅读与书写准备，目标 1–3。找生活中的字，聊聊它的用途。孩子想写时再试。这里的字是自选素材。',
  math:'科学 · 数学认知，目标 2。观察孩子怎样点数、比较、合并或拿走。可以先用实物试，再看数字。',
  reading:'语言 · 阅读与书写准备，目标 2。允许孩子指图、讲述或猜结局。读过一页只代表参与。',
  art:'艺术 · 表现与创造，目标 1、2。让孩子自己选画什么，听听画里的故事。猜图结果不评价画得好不好。'
};
function basis(key) {
  return () => wx.showModal({title:'活动依据',showCancel:false,
    content:key==='english' ? '参考英国文化教育协会 LearnEnglish Kids 家庭英语建议，用日常游戏和动作理解英语。主题和词汇由蛋蛋星球选编，孩子可以只听、指一指或做动作。' :
      '参考教育部《3-6岁儿童学习与发展指南》'+notes[key]});
}
module.exports = basis;
