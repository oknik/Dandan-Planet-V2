const { studyPage } = require('../../../utils/study-tracker.js');
studyPage('', '', {
  data: {
    easyChar: [
      '一','二','三','四','五','六','七','八','九','十',
      '大','小','多','少','人','车','工','左','右','上',
      '爸','妈','白','云','日','月','太','阳','牛','马',
      '金','木','水','火','土','天','田','地','衣','花',
      '内','外','下','公','母','爷','奶','兴','子','女',
    ],
    mediumChar: [
      '家','国','同','有','无','济','电','我','你','他',
      '学','习','体','民','得','因','果','由','其','前',
      '后','里','化','高','分','成','可','年','月','日',
      '时','秒','是','从','物','先','现','好','坏','说',
      '产','正','反','心','气','向','明','位','问','育',
    ],
    hardChar: [
      '商','越','复','影','酸','甜','苦','辣','咸','感',
      '情','理','省','市','区','县','东','西','南','北',
      '率','劳','动','光','荣','素','荤','书','诗','音',
      '医','院','食','堂','警','察','消','防','政','府',
      '族','养','自','律','红','橙','黄','绿','青','蓝',
    ],
    characters: [],
    currentCharacters: [],
    currentPage: 1,
    charactersPerPage: 25,
    totalPages: 0,
  },
  onLoad(options) {
    const characters = ({ easy:this.data.easyChar, medium:this.data.mediumChar, hard:this.data.hardChar })[options && options.level] || this.data.easyChar;
    const totalPages = Math.ceil(characters.length / this.data.charactersPerPage);
    this.setData({characters, totalPages}, () => this.updatePage());
  },
  updatePage() {
    const {currentPage, charactersPerPage, characters} = this.data;
    const start = (currentPage - 1) * charactersPerPage;
    this.setData({currentCharacters:characters.slice(start, start + charactersPerPage)});
  },
  // 上一页按钮点击事件
  prevPage() {
    if (this.data.currentPage > 1) {
      this.setData({ currentPage: this.data.currentPage - 1 }, () => {
        this.updatePage();
      });
    }
  },

  // 下一页按钮点击事件
  nextPage() {
    if (this.data.currentPage < this.data.totalPages) {
      this.setData({ currentPage: this.data.currentPage + 1 }, () => {
        this.updatePage();
      });
    }
  },

  // 汉字点击事件，跳转到学习页面
  onCharacterClick(e) {
    const character = e.currentTarget.dataset.character;
    if (!character) {
      return;
    }
    wx.navigateTo({
      url: `/pages/Chinese/hanzi-learn/hanzi-learn?character=${encodeURIComponent(character)}`,
    });
  },
});
