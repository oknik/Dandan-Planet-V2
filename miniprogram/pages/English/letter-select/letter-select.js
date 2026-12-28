const letterIcons = require('../letter-icons');
const { studyPage } = require('../../../utils/study-tracker');
const letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('').map((letter,index) => ({
  letter, icon:letterIcons[index]
}));
studyPage('', '', {
  data:{letters, lettersPerPage:9, currentPage:1, totalPages:Math.ceil(letters.length/9), lettersForCurrentPage:letters.slice(0,9)},
  getLettersForPage(page) {
    const start = (page - 1) * this.data.lettersPerPage;
    return letters.slice(start, start + this.data.lettersPerPage);
  },
  // 上一页按钮点击事件
  prevPage() {
    if (this.data.currentPage > 1) {
      this.setData({
        currentPage: this.data.currentPage - 1
      }, () => {
        this.updatePage();
      });
    }
  },

  // 下一页按钮点击事件
  nextPage() {
    if (this.data.currentPage < this.data.totalPages) {
      this.setData({
        currentPage: this.data.currentPage + 1
      }, () => {
        this.updatePage();
      });
    }
  },

  // 更新当前页的字母数据
  updatePage() {
    const lettersForCurrentPage = this.getLettersForPage(this.data.currentPage);
    this.setData({
      lettersForCurrentPage
    });
    console.log(this.data.lettersForCurrentPage);  // 打印检查更新后的数据
  },

  // 字母点击事件
  onLetterClick(e) {
    const letter = e.currentTarget.dataset.letter;
    wx.navigateTo({
      url: `/pages/English/letter-detail/letter-detail?letter=${letter}`, // 跳转到字母学习页面
    });
  },

})