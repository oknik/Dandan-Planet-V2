// index.js
const backgroundUrl = 'https://pic.imgdb.cn/item/6741f55bd29ded1a8c345248.jpg'
const nameUrl = 'https://pic.imgdb.cn/item/6721e774d29ded1a8c1f12cf.png'
const seeUrl = 'https://pic.imgdb.cn/item/67262438d29ded1a8cafcac2.png'
const unseeUrl = 'https://pic.imgdb.cn/item/6726243cd29ded1a8cafcdb2.png'
const apiBaseUrl=getApp().globalData.apiBaseUrl;
const { authMessage, sendVerificationCode } = require('../../utils/verification.js');
function loginError(res) {
  wx.showToast({title:authMessage(res), icon:'none'});
}

Page({
  data: {
    backgroundUrl: backgroundUrl,
    nameUrl: nameUrl,
    activeTab: 'password',
    userPhone: '',
    userPassword: '',
    seeUrl: seeUrl,
    unseeUrl: unseeUrl,
    passwordVisible: true,
    userCode: '',
  },

  onLoad() {
    if (wx.getStorageSync('child-device')) this.resumeChild();
  },

  openChild(data) {
    const app = getApp();
    const User = app.globalData.User;
    app.globalData.studyToken = data.study_token;
    app.setUserInfo(new User(data.username, data.userphone));
    wx.setStorageSync('child-device', data.device_key);
    wx.reLaunch({ url: '/pages/dashboard/dashboard' });
  },

  manualLogin() {
    this.setData({ retry:false, resuming:false, activeTab:'password' });
  },

  resumeChild() {
    if (this.data.resuming) return;
    this.setData({ resuming: true, retry: false });
    wx.request({
      url: apiBaseUrl + '/auth/child-resume', method: 'POST', timeout: 6000,
      header: { 'X-Child-Device': wx.getStorageSync('child-device') },
      success: res => {
        if (res.statusCode === 200) return this.openChild(res.data.response);
        if (res.statusCode === 401) wx.removeStorageSync('child-device');
        this.setData({ resuming: false, retry: res.statusCode !== 401 });
      },
      fail: () => this.setData({ resuming: false, retry: true }),
    });
  },

  onPhoneInput(event) {
    this.setData({
      userPhone: event.detail.value
    });
  },

  onCodeInput(event){
    this.setData({
      userCode: event.detail.value
    });
  },

  onPasswordInput(event) {
    this.setData({
      userPassword: event.detail.value
    });
  },

  switchTab(event) {
    const { name } = event.currentTarget.dataset;
    this.setData({
      activeTab: name
    });
  },

  togglePasswordVisibility() {
    this.setData({
      passwordVisible: !this.data.passwordVisible
    });
  },

  sendCode() {
    sendVerificationCode(this.data.userPhone, (code) => {
      this.setData({
        verificationCode: code
      });
      // 开始倒计时
      //this.startCountdown();
    });
  },

  onForgotPassword(){
    wx.navigateTo({
        url: '/pages/login/retrieve/retrieve'
      });
  },
  
  onLogin(){
    if (this.data.activeTab === 'password') {
      if (!this.data.userPhone || !this.data.userPassword) {
        wx.showToast({
          title: '请输入手机号和密码',
          icon: 'none',
        });
        return;
      }
      this.loginWithPassword();
    } else if (this.data.activeTab === 'code') {
      if (!this.data.userPhone || !this.data.userCode) {
        wx.showToast({
          title: '请输入手机号和验证码',
          icon: 'none',
        });
        return;
      }
      this.loginWithCode();
    }
  },

  // onLogin(){
  //   wx.navigateTo({
  //       url: '/pages/dashboard/dashboard'
  //     });
  // },

  loginWithPassword() {
    wx.request({
      url: `${apiBaseUrl}/auth/login`,
      method: 'POST',
      data: {
        phone_number: this.data.userPhone,
        password: this.data.userPassword,
      },
      success: (res) => {
        if (res.statusCode === 200) {
          this.openChild(res.data.response);
        } else {
          loginError(res);
        }
      },
      fail: (err) => {
        wx.showToast({
          title: '无法连接登录服务，请检查网络和后端地址',
          icon: 'none',
        });
        console.error('登录请求失败:', err);
      },
    });
  },

  loginWithCode() {
    wx.request({
      url: `${apiBaseUrl}/auth/login_with_code`,
      method: 'POST',
      data: {
        phone_number: this.data.userPhone,
        code: this.data.userCode,
      },
      success: (res) => {
        if (res.statusCode === 200) {
          this.openChild(res.data.response);
        } else {
          loginError(res);
        }
      },
      fail: (err) => {
        wx.showToast({
          title: '无法连接登录服务，请检查网络和后端地址',
          icon: 'none',
        });
        console.error('验证码登录请求失败:', err);
      },
    });
  },

  onRegister(){
    wx.navigateTo({
      url: '/pages/login/consent/consent'
    });
  }
})
