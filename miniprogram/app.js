// app.js
const avatarUrlDefault = 'https://pic.imgdb.cn/item/6766b4a7d0e0a243d4e7ceb0.jpg';

class User {
    constructor(name, phone, avatarUrl = avatarUrlDefault) {
      this.userName = name;
      this.userAvatar = avatarUrl;
      this.userPhone = phone;
    }

    // 获取用户信息
    getUserInfo() {
        return {
          userName: this.userName,
          userAvatar: this.userAvatar,
          userPhone: this.userPhone,
        };
    }
}

App({
    globalData: {
      userInfo:null,
      User: User, 
      // 使用当前 iPad 和电脑都能访问的调试地址。
      apiBaseUrl:'http://100.81.85.174:8000',
    },
    setUserInfo(userInfo) {
      this.globalData.userInfo = userInfo;
    },
});
