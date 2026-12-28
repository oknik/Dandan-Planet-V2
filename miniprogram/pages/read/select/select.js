const { studyPage } = require('../../../utils/study-tracker');
const bilingual = require('../world').map(({id,code,name,zh,lines,level})=>({
  id,name,zh,level,url:'/pages/read/'+code+'.jpg',cover:'📖',note:lines.length+' 页'
}));
studyPage('', '', {
  onLoad() {
    const fox = require('../fox');
    const books = fox.catalog();
    if (!books.length) return;
    const groups = fox.series.map(group=>({
      title:group.title,label:group.label,level:group.level,
      books:books.filter(book=>book.level===group.level).map(({id,name,zh,url,count})=>({id,name,zh,url,count}))
    }));
    this.covers = groups.map(group=>group.books.map(book=>book.url));
    if (fox.deviceAccess()) groups.forEach(group=>group.books.forEach(book=>{book.url='';}));
    this.setData({groups,shelves:[...this.data.shelves,{title:'Little Fox',books:[]}],selected:1});
  },
  onStudyReady() {
    const fox = require('../fox');
    if (!fox.deviceAccess()) return;
    const i = this.data.seriesIndex;
    this.covers[i].forEach((url,j)=>{
      if (this.data.groups[i].books[j].url) return;
      fox.download(url,path=>this.setData({['groups['+i+'].books['+j+'].url']:path}));
    });
  },
  chooseSeries(e) {
    this.setData({seriesIndex:Number(e.currentTarget.dataset.index)},()=>this.onStudyReady());
  },
  basis:require('../../../utils/basis')('reading'),
  coverFailed(e) {
    const {group, index} = e.currentTarget.dataset;
    this.setData({['shelves['+group+'].books['+index+'].url']:''});
  },
  chooseShelf(e) {
    const selected = Number(e.currentTarget.dataset.index);
    this.setData({selected});
    this.sayHint(this.data.shelves[selected].title);
  },
  chooseLevel(e) {
    this.setData({level:Number(e.currentTarget.dataset.level)});
  },
  openLibrary(e) {
    const library = this.data.libraries[e.currentTarget.dataset.index];
    wx.showModal({
      title:library.name, content:library.tip+' 复制网址后，请在浏览器中打开。',
      confirmText:'复制网址',
      success:res=>{
        if (res.confirm) wx.setClipboardData({data:library.url,fail:()=>wx.showModal({
          title:library.name,content:library.url,showCancel:false
        })});
      }
    });
  },
  data:{
    groups:[],seriesIndex:1,selected:0,level:0,levels:['全部','L1 短句','L2 故事'],
    libraries:[
      {name:'牛津阅读树',label:'Oxford Owl',tip:'注册或登录免费书库，选择 Oxford Reading Tree。建议用平板或电脑阅读。',url:'https://home.oxfordowl.co.uk/reading/free-ebooks/'},
      {name:'Little Fox',label:'汽车学校',tip:'查看 Tire Town School 官方系列目录，部分剧集需要订阅。',url:'https://www.littlefox.com/en/readers/contents_list_v2/FS0084'}
    ],
    shelves:[{title:'双语',books:bilingual}]
  }
});
