const series = [
  {title:'Tire Town School', label:'汽车学校', level:1, start:2001, episodes:[
    ['C0006725',"Eddy's First Day",'艾迪上学第一天',11],
    ['C0006760','New Friends','新朋友',10],
    ['C0006757','Racing Zippy','和齐皮赛跑',11],
    ['C0006756','Crash!','撞车啦！',11]
  ]},
  {title:'Bird and Kip', label:'小鸟和基普', level:2, start:2101, episodes:[
    ['C0005738','A Perfect Tree','一棵完美的树',8],
    ['C0005739',"Bird's New Neighbor",'小鸟的新邻居',8],
    ['C0005740','Acorn Gumbo','橡果浓汤',8]
  ]},
  {title:'South Street School', label:'南街小学', level:3, start:2201, episodes:[
    ['C0003752','The First Day of School','开学第一天',10],
    ['C0003491','Meeting Miss Gray','初见格雷老师',12],
    ['C0003475','Big Plans','大计划',10],
    ['C0005009','Mouse Math','小老鼠学数学',13]
  ]}
];
function catalog() {
  const origin = getApp().globalData.apiBaseUrl.replace(/\/+$/, '');
  return series.reduce((books,group)=>books.concat(group.episodes.map(([code,name,zh,count],index)=>{
    const base = origin+'/personal-books/'+code+'/';
    const contentUrl = Array.from({length:count},(_,i)=>({
      id:i+1,url:base+'p-'+('0'+(i+2)).slice(-2)+'.jpg'
    }));
    return {id:group.start+index,series:group.title,level:group.level,name,zh,count,base,url:base+'p-01.jpg',english:true,contentUrl};
  })),[]);
}
// Native image tags cannot send the study header. Load device images
// through WeChat's temporary files without putting credentials in URLs.
function deviceAccess() {
  return !/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?\/?$/.test(getApp().globalData.apiBaseUrl);
}
function header() {
  return {'X-Study-Token':getApp().globalData.studyToken};
}
function download(url,done) {
  wx.downloadFile({url,header:header(),timeout:15000,
    success:res=>done(res.statusCode===200 ? res.tempFilePath : ''),
    fail:()=>done('')
  });
}
module.exports = {catalog,series,deviceAccess,header,download};
