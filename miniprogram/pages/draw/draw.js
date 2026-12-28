const pencilUrl = '/pages/draw/art/pencil.jpg';
const rubberUrl = '/pages/draw/art/rubber.png';
const clearUrl = '/pages/draw/art/clear.jpg';
const submitUrl = '/pages/draw/art/submit.jpg';
const defaultQuestionUrl = '/pages/draw/art/defaultQuestion.jpg';

const draft = require('./draft');

function getWindowMetrics() {
  if (typeof wx.getWindowInfo === 'function') {
    try {
      return wx.getWindowInfo();
    } catch (e) {
      // ignore and fall back
    }
  }
  return wx.getSystemInfoSync();
}

const { studyPage } = require('../../utils/study-tracker.js');
studyPage('draw', '自由绘画', {
  basis:require('../../utils/basis')('art'),
  data: {
    ink:'#000000',
    palette:['#000000','#cb354a','#ed8124','#108565','#2263bc','#894bad'],
    idea:-1,
    ideas:['一条线跑出去玩，会遇见谁？','画一种你听见的声音。','如果雨有颜色，你想画什么样的雨？','给画起个名字，讲讲里面发生了什么。'],
    drawUrl: rubberUrl,
    clearUrl,
    submitUrl,
    questionUrl: defaultQuestionUrl,
    candidates: [],
    canvasSize: 400,
    chineseContent: '是什么呢？',
    englishContent: 'What is it?',
  },
  canvas: null,
  ctx: null,
  canvasWidth: 400,
  canvasHeight: 400,
  canvasRect: null,
  isDrawing: false,
  isErasing: false,
  isSubmitting: false,
  lastX: 0,
  lastY: 0,
  lastEntag: '',
  lastChtag: '',

  ...draft.tools,
  onLoad(opts = {}) {
    const app = getApp().globalData;
    const ref = opts.reference && app.paintReference;
    app.paintReference = null;
    if (ref) this.setData({ referenceImage:ref.image });
    this.resetStrokes();
    const metrics = getWindowMetrics();
    const windowWidth = (metrics && metrics.windowWidth) || 375;
    const windowHeight = (metrics && metrics.windowHeight) || 667;
    const canvasSize = windowWidth >= 600
      ? Math.floor(Math.min(windowWidth - 170, windowHeight * 0.42, 560))
      : Math.max(220, Math.min(280, Math.floor(windowWidth - 102), Math.floor(windowHeight * 0.42)));

    this.setData({ canvasSize }, () => {
      wx.nextTick(() => {
        this.initCanvas();
      });
    });
  },


  onUnload() {
    this.resetStrokes();
  },

  initCanvas() {
    wx.createSelectorQuery()
      .in(this)
      .select('#myCanvas')
      .fields({ node: true, size: true, rect: true })
      .exec((res) => {
        const info = res && res[0];
        if (!info || !info.node) {
          console.error('未能获取画布节点');
          return;
        }

        this.canvas = info.node;
        this.ctx = this.canvas.getContext('2d');

        const metrics = getWindowMetrics();
        const dpr = (metrics && metrics.pixelRatio) || 2;
        const width = info.width || this.data.canvasSize;
        const height = info.height || this.data.canvasSize;

        this.canvasWidth = width;
        this.canvasHeight = height;
        this.canvasRect = { left: info.left || 0, top: info.top || 0 };

        this.canvas.width = width * dpr;
        this.canvas.height = height * dpr;
        this.ctx.scale(dpr, dpr);

        this.ctx.lineCap = 'round';
        this.ctx.lineJoin = 'round';
        this.applyBrushStyle();

        this.ctx.fillStyle = '#FFFFFF';
        this.ctx.fillRect(0, 0, width, height);
        if (this.strokes.length) this.repaint();
      });
  },

  pickInk(e) {
    if (this.isDrawing) return;
    this.isErasing = false;
    this.setData({ink:e.currentTarget.dataset.ink,erasing:false,drawUrl:rubberUrl});
    this.applyBrushStyle();
  },
  inspiration() {
    const idea = (this.data.idea+1)%this.data.ideas.length;
    this.setData({idea});
    this.sayHint(this.data.ideas[idea]);
  },
  applyBrushStyle(ink=this.data.ink) {
    if (!this.ctx) return;
    if (this.isErasing) {
      this.ctx.strokeStyle = '#FFFFFF';
      this.ctx.lineWidth = 24;
    } else {
      this.ctx.strokeStyle = ink;
      this.ctx.lineWidth = 8;
    }
  },

  getTouchPoint(event) {
    const touch = (event.touches && event.touches[0]) || (event.changedTouches && event.changedTouches[0]);
    if (!touch) return null;
    if (typeof touch.x === 'number' && typeof touch.y === 'number') {
      return { x: touch.x, y: touch.y };
    }
    const rect = this.canvasRect || { left: 0, top: 0 };
    return {
      x: (touch.clientX || 0) - rect.left,
      y: (touch.clientY || 0) - rect.top,
    };
  },

  // 用户触摸开始
  handleTouchStart(event) {
    if (!this.ctx) return;
    const pt = this.getTouchPoint(event);
    if (!pt) return;

    if (this.drawingId || this.data.rejected) this.resetGuess();
    this.strokes.push([this.isErasing || this.data.ink]);
    this.cleared = null;
    this.remember(pt);
    this.isDrawing = true;
    this.lastX = pt.x;
    this.lastY = pt.y;

    this.applyBrushStyle();
    this.ctx.beginPath();
    this.ctx.moveTo(pt.x, pt.y);
    this.ctx.lineTo(pt.x + 0.01, pt.y + 0.01);
    this.ctx.stroke();
  },

  // 用户触摸移动
  handleTouchMove(event) {
    if (!this.isDrawing || !this.ctx) return;
    const pt = this.getTouchPoint(event);
    if (!pt) return;

    this.applyBrushStyle();
    this.ctx.beginPath();
    this.remember(pt);
    this.ctx.moveTo(this.lastX, this.lastY);
    this.ctx.lineTo(pt.x, pt.y);
    this.ctx.stroke();

    this.lastX = pt.x;
    this.lastY = pt.y;
  },

  // 用户触摸结束
  handleTouchEnd() {
    this.isDrawing = false;
  },

  // 切换画笔 / 橡皮擦模式
  toggleEraser() {
    this.isErasing = !this.isErasing;
    this.applyBrushStyle();
    this.setData({
      erasing: this.isErasing, drawUrl: this.isErasing ? pencilUrl : rubberUrl,
    });
  },

  // 清除整个画布
  clearCanvas() {
    if (!this.ctx) return;
    this.ctx.fillStyle = '#FFFFFF';
    if (this.strokes.length) this.cleared = this.strokes;
    this.strokes = [];
    this.ctx.fillRect(0, 0, this.canvasWidth, this.canvasHeight);
    this.resetGuess();
  },

  resetGuess() {
    this.lastEntag = this.lastChtag = this.drawingId = '';
    this.setData({ chosen:false, selectedCard:null, retryImage:false, candidates: [], rejected: false, questionUrl: defaultQuestionUrl,
      chineseContent: '是什么呢？', englishContent: 'What is it?' });
  },

  showCards(cards, uncertain) {
    const base = getApp().globalData.apiBaseUrl;
    const candidates = cards.map(card => {
      const tag = card.entag.replace(/ /g, '_');
      const remote = card.image_path ? base + card.image_path : '';
      const src = /^[a-z_-]+$/.test(tag) ? '/pages/draw/cards/' + tag + '.jpg' : remote;
      return { ...card, src, remote };
    });
    this.setData({candidates, uncertain}, () => {
      wx.pageScrollTo({selector:'.guess-panel', duration:250});
    });
  },

  cardFailed(event) {
    const index = event.currentTarget.dataset.index;
    const card = index == null ? this.data.selectedCard : this.data.candidates[index];
    if (card && card.remote && card.src !== card.remote) {
      if (index == null) this.setData({questionUrl:card.remote, selectedCard:{...card, src:card.remote}});
      else this.setData({['candidates[' + index + '].src']:card.remote});
      return;
    }
    this.imageFailed();
  },

  chooseGuess(event) {
    const card = this.data.candidates[event.currentTarget.dataset.index];
    if (!card) return;
    this.lastEntag = card.entag;
    this.lastChtag = card.chtag;
    this.setData({ chosen:true, selectedCard:card, letterLink:draft.links[card.entag] || '', candidates: [], questionUrl: card.src, chineseContent: card.chtag,
      englishContent: card.entag });
    this.recordStudy('confirm', card.chtag + ' · ' + card.entag, this.drawingId);
    this.playVoice(card.entag, card.chtag);
  },

  rejectGuess() {
    this.recordStudy('reject', '保留原画', this.drawingId);
    this.resetGuess();
    this.setData({ rejected: true, chineseContent: '继续画吧！', englishContent: 'Keep drawing!' });
  },

  // 点击识别结果区域可重复跟读
  replayVoice() {
    if (this.lastEntag && this.lastChtag) {
      this.recordStudy('replay', this.lastChtag + ' · ' + this.lastEntag, this.drawingId);
      this.playVoice(this.lastEntag, this.lastChtag);
    }
  },

  playVoice(entag, chtag) {
    require('../../utils/playaudio').speak([[chtag, 2], [entag, 5]]);
  },

  // 提交绘画的草图
  submit() {
    if (this.isSubmitting) {
      return;
    }
    if (!this.canvas) {
      wx.showToast({
        title: '画布初始化中，请稍候',
        icon: 'none',
      });
      return;
    }

    const apiBaseUrl = getApp().globalData.apiBaseUrl;
    const uploadUrl = `${apiBaseUrl}/sketch/upload_image`;

    this.isSubmitting = true;
    wx.showLoading({
      title: '识图中...',
      mask: true,
    });

    wx.canvasToTempFilePath({
      canvas: this.canvas,
      fileType: 'png',
      success: (res) => {
        const tempFilePath = res.tempFilePath;
        wx.uploadFile({
          filePath: tempFilePath,
          name: 'file',
          url: uploadUrl,
          header: { 'X-Study-Token': getApp().globalData.studyToken },
          success: (uploadRes) => {
            this.isSubmitting = false;
            wx.hideLoading();

            let data = null;
            try {
              data = typeof uploadRes.data === 'string' ? JSON.parse(uploadRes.data) : uploadRes.data;
            } catch (parseErr) {
              console.error('解析识图响应失败:', parseErr, uploadRes.data);
            }

            if (!data || uploadRes.statusCode >= 400) {
              wx.showToast({
                title: '再点一次试试看',
                icon: 'none',
              });
              return;
            }

            if (data.empty) {
              wx.showToast({
                title: '请先在画板上画一幅画哦~',
                icon: 'none',
              });
              return;
            }

            if (!data.candidates || !data.candidates.length) {
              wx.showToast({ title: '再画一笔试试看', icon: 'none' });
              return;
            }
            this.resetGuess();
            this.drawingId = data.drawing_id;
            this.sayHint(data.uncertain ? '蛋蛋还没猜准，选一张最像的吧。都不像就接着画。' : '你画的是哪一张呀？点一点吧。');
            this.showCards(data.candidates, data.uncertain);
          },
          fail: (error) => {
            this.isSubmitting = false;
            wx.hideLoading();
            console.error('Upload failed:', uploadUrl, error);
            wx.showToast({
              title: '画还在，点提交再试一次',
              icon: 'none',
            });
          },
        });
      },
      fail: (error) => {
        this.isSubmitting = false;
        wx.hideLoading();
        console.error('Canvas to temp file failed:', error);
        wx.showToast({
          title: '画还在，点提交再试一次',
          icon: 'none',
        });
      },
    });
  },
});
