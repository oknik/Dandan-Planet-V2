const pace = require('../pace');
const { practice } = require('../practice.js');
const { audioPlayer } = require('../../../utils/playaudio');
const { studyPage } = require('../../../utils/study-tracker');

studyPage('math', '比大小', {
  ...practice,
  data:{ num1:0, num2:0, choice:'' },
  onLoad() { this.generateRandomNumbers(); },
  generateRandomNumbers() {
    const max = pace.begin(this, 'compare');
    this.setData({num1:pace.integers(max), num2:pace.integers(max), choice:''});
  },
  choose(choice) {
    if (this.data.solved) return;
    this.setData({choice});
    audioPlayer('/pages/math/sounds/' + choice + '.mp3');
  },
  onBig() { this.choose('big'); },
  onSame() { this.choose('same'); },
  onSmall() { this.choose('small'); },
  onNext() {
    this.resetPractice();
    this.generateRandomNumbers();
  }
});
