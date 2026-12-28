const { studyPage } = require('../../../utils/study-tracker');
const sound = require('../../../utils/playaudio');
const world = require('../world');
function bilingualBook(book) {
  const base = '/static/read/world/'+book.code+'/';
  const voices = '/static/child/read/world/'+book.code+'/';
  const contentUrl = book.lines.map(([line,zh],i)=>({
    id:i+1,line,zh,url:getApp().globalData.apiBaseUrl+base+(i+2)+'.jpg',
    audio:voices+(i+2)+'-en.mp3',mandarin:voices+(i+2)+'-zh.mp3'
  }));
  return {...book,english:true,useDirectAudio:true,audioUrl:voices+'1-en.mp3',contentUrl};
}
const questions = ['你在画面里发现了什么？','刚才发生了什么？能讲给我听吗？','猜猜接下来会怎样？','你最喜欢哪一页？为什么？'];
studyPage('reading','绘本阅读',{
  data:{failedPages:{},index:0,pages:[],question:0,questions},
  sheetFailed(e) {
    this.setData({failedPages:{...this.data.failedPages, [e.currentTarget.dataset.sheet]:true}});
    this.imageFailed();
  },
  retryPicture() {
    this.setData({retryImage:false, failedPages:{}});
    if (this.episode) this.loadEpisode();
  },
  onLoad({id}) {
    const fox = require('../fox').catalog().find(b=>b.id===Number(id));
    if (fox) {
      this.episode = fox;
      const device = require('../fox').deviceAccess();
      this.showBook(device ? {...fox,contentUrl:fox.contentUrl.map(p=>({...p,url:''}))} : fox);
      if (!device) this.loadEpisode();
      return;
    }
    const source = world.find(b=>b.id===Number(id));
    if (!source) return wx.navigateBack();
    this.showBook(bilingualBook(source),source);
  },
  loadEpisode() {
    const fox = require('../fox');
    const book = this.episode;
    if (fox.deviceAccess()) {
      this.pending = this.pending || new Set();
      book.contentUrl.forEach((page,i)=>{
        if (Math.abs(this.data.index-i)>2 || this.data.pages[i].url || this.pending.has(i)) return;
        this.pending.add(i);
        fox.download(page.url,path=>{
          this.pending.delete(i);
          if (path) this.setData({['pages['+i+'].url']:path});
          else this.sheetFailed({currentTarget:{dataset:{sheet:i}}});
        });
      });
    }
    if (this.data.pages[0].line) return;
    wx.request({url:book.base+'lines.json',header:fox.header(),success:res=>{
      if (res.statusCode===200 && Array.isArray(res.data) && res.data.length===book.count) {
        this.setData({pages:this.data.pages.map((page,i)=>({...page,line:res.data[i]}))});
      }
    }});
  },
  showBook(book,source) {
    const id = book.id;
    this.bookmark = 'book:'+getApp().globalData.userInfo.userPhone+':'+id;
    const saved = wx.getStorageSync(this.bookmark);
    const pages = book.contentUrl;
    this.voice = 3;
    this.titleAudio = book.useDirectAudio && book.audioUrl;
    this.setData({source:source ? {code:source.code,credit:source.credit,license:source.license} : null,
      showChinese:false,fox:!!book.base,series:book.series || "",bookName:book.name,pages,index:Math.max(0,pages.findIndex(p=>'sheet-'+p.id===saved))});
  },
  preloadPage() {
    const page = this.data.pages[this.data.index];
    if (page) sound.preload([page.audio,page.mandarin]);
  },
  onStudyReady() {
    if (this.episode && require('../fox').deviceAccess()) this.loadEpisode();
    if (!this.data.guideText) this.playTitleAudio();
    this.preloadPage();
  },
  onHide:sound.stopAudio,
  onUnload:sound.stopAudio,
  zoom() {
    this.setData({zoomed:!this.data.zoomed});
  },
  playTitleAudio() {
    if (this.titleAudio) sound.audioPlayer(this.titleAudio,()=>sound.speak([[this.data.bookName,this.voice]]));
    else sound.speak([[this.data.bookName,this.voice]]);
  },
  turn(e) {
    const index = e.detail.current;
    if (e.type==='change' && !e.detail.source) return;
    if (index<0 || index>=this.data.pages.length || index===this.data.index) return;
    sound.stopAudio();
    this.setData({index,question:0,zoomed:false});
    if (this.episode) this.loadEpisode();
    this.preloadPage();
    wx.setStorageSync(this.bookmark,'sheet-'+this.data.pages[index].id);
  },
  flip(e) { this.turn({detail:{current:this.data.index+Number(e.currentTarget.dataset.step)}}); },
  ask() {
    const {pages,index,question} = this.data;
    this.sayHint(pages[index].ask || questions[question]);
  },
  changeQuestion() { this.setData({question:(this.data.question+1)%questions.length}); },
  toggleChinese() {
    this.setData({showChinese:!this.data.showChinese});
  },
  playChinese() {
    const page = this.data.pages[this.data.index];
    this.recordStudy('read',this.data.bookName+' · 第'+page.id+'页');
    sound.audioPlayer(page.mandarin,()=>sound.speak([[page.zh,0]]));
  },
  playAudio() {
    const {pages,index,bookName} = this.data;
    const page = pages[index];
    this.recordStudy('read',bookName+' · 第'+page.id+'页');
    if (page.audio) sound.audioPlayer(page.audio,()=>page.line ? sound.speak([[page.line,this.voice]]) : this.ask());
    else if (page.line) sound.speak([[page.line,this.voice]]);
    else if (this.data.fox) wx.showToast({title:'朗读内容未加载，请重新打开',icon:'none'});
    else this.ask();
  }
});
