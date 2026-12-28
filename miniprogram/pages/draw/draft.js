const links = { apple:'果', sun:'日', heart:'心', flower:'花', tree:'木', house:'家',
  car:'车', bicycle:'车', book:'书', moon:'月', cloud:'云', snowman:'人', fire:'火',
  watermelon:'水', horse:'马', cow:'牛', mountain:'大', bird:'小', cat:'小' };

const tools = {
  resetStrokes() {
    this.strokes = [];
    this.cleared = null;
    this.isDrawing = false;
  },
  remember(pt) {
    const stroke = this.strokes[this.strokes.length-1];
    const x = Math.round(pt.x * 1000 / this.canvasWidth);
    const y = Math.round(pt.y * 1000 / this.canvasHeight);
    if (stroke.length > 1 && stroke[stroke.length-2] === x && stroke[stroke.length-1] === y) return;
    stroke.push(x, y);
  },
  repaint() {
    const ctx = this.ctx;
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, this.canvasWidth, this.canvasHeight);
    const erasing = this.isErasing;
    for (const [erase, ...points] of this.strokes) {
      // Old drafts used false for black ink and true for the eraser.
      this.isErasing = erase === true;
      this.applyBrushStyle(typeof erase === 'string' ? erase : '#000000');
      ctx.beginPath();
      const x = points[0]*this.canvasWidth/1000, y = points[1]*this.canvasHeight/1000;
      ctx.moveTo(x,y);
      ctx.lineTo(x+0.01,y+0.01);
      for (let i=2; i<points.length; i+=2) ctx.lineTo(points[i]*this.canvasWidth/1000,points[i+1]*this.canvasHeight/1000);
      ctx.stroke();
    }
    this.isErasing = erasing;
    this.applyBrushStyle();
  },
  undo() {
    if (!this.ctx || this.isSubmitting) return;
    if (this.strokes.length) this.strokes.pop();
    else if (this.cleared) this.strokes = this.cleared;
    this.cleared = null;
    this.resetGuess();
    this.repaint();
  },
  explore(event) {
    const action = event.currentTarget.dataset.action;
    if (action === 'listen') return this.replayVoice();
    if (action === 'write' && this.data.letterLink) {
      wx.navigateTo({url:'/pages/Chinese/hanzi-learn/hanzi-learn?character=' + encodeURIComponent(this.data.letterLink)});
    }
    if (action === 'count') {
      getApp().globalData.countCard = {src:this.data.questionUrl, name:this.lastChtag};
      wx.navigateTo({url:'/pages/math/count/count'});
    }
    if (action === 'draw') this.resetGuess();
  },
};
module.exports = { tools, links };
