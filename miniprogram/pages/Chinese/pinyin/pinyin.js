const { audioPlayer } = require('../../../utils/playaudio');
const pinyinAudioBase = '/pages/Chinese/pinyin/sounds/child';

// 韵母使用对应的音节录音。声母没有独立元音，使用对应的教学音节。
const pinyinAudio = {
    a: `${pinyinAudioBase}/yunmu/a.mp3`,
    o: `${pinyinAudioBase}/yunmu/o.mp3`,
    e: `${pinyinAudioBase}/yunmu/e.mp3`,
    i: `${pinyinAudioBase}/yunmu/yi.mp3`,
    u: `${pinyinAudioBase}/yunmu/wu.mp3`,
    v: `${pinyinAudioBase}/yunmu/yu.mp3`,
    ai: `${pinyinAudioBase}/yunmu/ai.mp3`,
    ei: `${pinyinAudioBase}/yunmu/ei1.mp3`,
    ui: `${pinyinAudioBase}/yunmu/wei.mp3`,
    ao: `${pinyinAudioBase}/yunmu/ao.mp3`,
    ou: `${pinyinAudioBase}/yunmu/ou.mp3`,
    iu: `${pinyinAudioBase}/yunmu/you.mp3`,
    ie: `${pinyinAudioBase}/yunmu/ye.mp3`,
    ve: `${pinyinAudioBase}/yunmu/yue.mp3`,
    er: `${pinyinAudioBase}/yunmu/er.mp3`,
    an: `${pinyinAudioBase}/yunmu/an.mp3`,
    en: `${pinyinAudioBase}/yunmu/en.mp3`,
    in: `${pinyinAudioBase}/yunmu/yin.mp3`,
    un: `${pinyinAudioBase}/yunmu/wen1.mp3`,
    vn: `${pinyinAudioBase}/yunmu/yun.mp3`,
    ang: `${pinyinAudioBase}/yunmu/ang.mp3`,
    eng: `${pinyinAudioBase}/yunmu/eng.mp3`,
    ing: `${pinyinAudioBase}/yunmu/ying.mp3`,
    ong: `${pinyinAudioBase}/yunmu/weng.mp3`,
    b: `${pinyinAudioBase}/shengmu/bo.mp3`,
    p: `${pinyinAudioBase}/shengmu/po.mp3`,
    m: `${pinyinAudioBase}/shengmu/mo.mp3`,
    f: `${pinyinAudioBase}/shengmu/fa.mp3`,
    d: `${pinyinAudioBase}/shengmu/de.mp3`,
    t: `${pinyinAudioBase}/shengmu/ta.mp3`,
    n: `${pinyinAudioBase}/shengmu/ne.mp3`,
    l: `${pinyinAudioBase}/shengmu/le.mp3`,
    g: `${pinyinAudioBase}/shengmu/ge.mp3`,
    k: `${pinyinAudioBase}/shengmu/ke.mp3`,
    h: `${pinyinAudioBase}/shengmu/he.mp3`,
    j: `${pinyinAudioBase}/shengmu/ji.mp3`,
    q: `${pinyinAudioBase}/shengmu/qi.mp3`,
    x: `${pinyinAudioBase}/shengmu/xi.mp3`,
    zh: `${pinyinAudioBase}/shengmu/zhi.mp3`,
    ch: `${pinyinAudioBase}/shengmu/chi.mp3`,
    sh: `${pinyinAudioBase}/shengmu/shi.mp3`,
    r: `${pinyinAudioBase}/shengmu/reng.mp3`,
    z: `${pinyinAudioBase}/shengmu/zi.mp3`,
    c: `${pinyinAudioBase}/shengmu/ci.mp3`,
    s: `${pinyinAudioBase}/shengmu/si.mp3`,
    y: `${pinyinAudioBase}/shengmu/yi.mp3`,
    w: `${pinyinAudioBase}/shengmu/wu.mp3`,
};

const { studyPage } = require('../../../utils/study-tracker');
studyPage('chinese', '拼音点读', {
  data: {
    groupIndex:0,
    groups: ['韵母','声母'].map((title,i) => ({
      title, items: Object.keys(pinyinAudio).filter(key => pinyinAudio[key].includes(i ? '/shengmu/' : '/yunmu/'))
        .map(key => ({key, label:key.replace('v','ü')}))
    }))
  },
  pickGroup(e) {
    const groupIndex = Number(e.currentTarget.dataset.index);
    this.setData({groupIndex, active:''});
    this.sayHint(this.data.groups[groupIndex].title);
  },
  playAudio(e) {
    const key = e.currentTarget.dataset.text;
    if (!pinyinAudio[key]) return;
    this.setData({active:key});
    audioPlayer(pinyinAudio[key]);
    this.recordStudy('replay', '拼音 · ' + key.replace('v','ü'));
  }
});
