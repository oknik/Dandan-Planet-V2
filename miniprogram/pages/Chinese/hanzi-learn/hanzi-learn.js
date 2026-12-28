// pages/Chinese/hanzi-learn/hanzi-learn.js
const { pictures, examples } = require('../pictures');
const { pinyin } = require('pinyin-pro');
const { createLocalHanziWriter, getWindowMetrics } = require('../../../utils/hanzi-writer-helper.js');

const { studyPage } = require('../../../utils/study-tracker.js');
studyPage('chinese', '汉字练习 ', {
  voiceClips: require('../sounds'),
  data: {
    character: '',
    writerSize: 400,
    pinyinval: '',
    rewardImageVisible: false,
    audioFilePath: '',
    previousCharacter: '',
  },

  onLoad(options) {
    this.rewardTimer = null;

    let character = (options && options.character) || '日';
    if (character) {
      try {
        character = decodeURIComponent(character);
      } catch (e) {
        // 保持原始字符
      }
    }

    if (!character) {
      console.error('Character is missing or invalid.');
      return;
    }

    const metrics = getWindowMetrics();
    const windowWidth = (metrics && metrics.windowWidth) || 375;
    const windowHeight = (metrics && metrics.windowHeight) || 667;
    const writerSize = windowWidth >= 600
      ? 400
      : Math.max(220, Math.min(320, Math.floor(windowWidth * 0.76), Math.floor(windowHeight * 0.44)));

    const pinyinval = pinyin(character);

    this.setData(
      {
        character,
        writerSize,
        pinyinval,
        picture: pictures[character] || '',
        example: examples[character] || '',
      },
      () => {
        wx.nextTick(() => {
          this.drawCharacter(character);
        });
      }
    );
  },

  onUnload() {
    if (this.rewardTimer) {
      clearTimeout(this.rewardTimer);
      this.rewardTimer = null;
    }
    if (this.writerCtx && !this.writerCtx.isDestroyed) {
      this.writerCtx.destroy();
      this.writerCtx = null;
    }
  },

  // 绘制单个汉字
  drawCharacter(character) {
    if (this.writerCtx && !this.writerCtx.isDestroyed) {
      this.writerCtx.destroy();
    }
    this.writerCtx = createLocalHanziWriter({
      id: 'hz',
      character,
      page: this,
      showOutline: true,
      showCharacter: true,
    });
  },

  // 笔顺演示
  showStrokes() {
    if (!this.writerCtx || this.writerCtx.isDestroyed) {
      return;
    }
    this.clearRewardModal();
    this.writerCtx.showOutline();
    this._writing = false;
    this.writerCtx.loopCharacterAnimation();
  },

  // 汉字读音
  readExample() {
    this.sayHint(this.data.character + '，' + this.data.example);
  },

  playVoice() {
    const character = this.data.character;
    if (!character) {
      return;
    }
    this.recordStudy('replay', '汉字 · ' + character);
    require('../../../utils/playaudio').speak(character, undefined, this.voiceClips);
  },

  // 笔顺描红
  writeQuiz() {
    if (!this.writerCtx || this.writerCtx.isDestroyed) {
      return;
    }
    this.clearRewardModal();
    this.writerCtx.showOutline();
    this._writing = true;
    this.writerCtx.quiz({
      showHintAfterMisses: 2,
      highlightOnComplete: true,
      onMistake: (strokeData) => {
        const misses = strokeData.mistakesOnStroke || 1;
        this.sayHint(misses === 1 ? '慢慢来，再试一笔。' : misses === 2 ?
          '看看亮起来的这一笔。' : '跟着亮光画，点左边还能看完整笔顺。', 'demo');
        console.log('Stroke mistake on stroke ' + strokeData.strokeNum, strokeData);
      },
      onComplete: (summaryData) => {
        this.recordStudy('write_done', this.data.character);
        this._writing = false;
        this.sayHint('一笔一笔，写完啦！', 'good');
        console.log('Finished drawing ' + summaryData.character, summaryData);

        if (summaryData.totalMistakes === 0) {
          this.writerCtx.showCharacter();
          this.setData({
            rewardImageVisible: true,
          });

          this.rewardTimer = setTimeout(() => {
            this.rewardTimer = null;
            if (!this.writerCtx || this.writerCtx.isDestroyed) {
              return;
            }
            this.writerCtx.showCharacter();
            this.writerCtx.showOutline();
            this.setData({
              rewardImageVisible: false,
            });
          }, 5000);
        }
      },
    });
  },

  clearRewardModal() {
    if (this.rewardTimer) {
      clearTimeout(this.rewardTimer);
      this.rewardTimer = null;
    }
    if (this.data.rewardImageVisible) {
      this.setData({
        rewardImageVisible: false,
      });
    }
  },

  // 点击图片或遮罩隐藏奖励图片并恢复汉字显示
  hideRewardImage() {
    this.clearRewardModal();
    if (this.writerCtx && !this.writerCtx.isDestroyed) {
      this.writerCtx.showCharacter();
      this.writerCtx.showOutline();
    }
  },
});
