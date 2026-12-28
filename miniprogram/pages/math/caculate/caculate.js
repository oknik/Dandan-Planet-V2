const pace = require('../pace');
const { practice } = require('../practice.js');
const { audioPlayer } = require('../../../utils/playaudio');
const { studyPage } = require('../../../utils/study-tracker');

studyPage('math', '算一算', {
  ...practice,
  data: {
    num1:0, num2:0, operator:'+', result:null,
    imageData2:Array.from({length:11}, (_,name) => ({name}))
  },
  onLoad() { this.generateMathProblem(); },
  generateMathProblem() {
    const max = pace.begin(this,'calculate');
    const {num1,num2,operator} = pace.problem(max, Math.random() > .5 ? '+' : '-');
    this.setData({num1,num2,operator,result:null});
  },
  onChoose(event) {
    if (this.data.solved) return;
    const result = Number(event.currentTarget.dataset.index);
    this.setData({result});
    audioPlayer('/pages/math/sounds/number/' + result + '.mp3');
  },
  onNext() {
    this.resetPractice();
    this.generateMathProblem();
  }
});
