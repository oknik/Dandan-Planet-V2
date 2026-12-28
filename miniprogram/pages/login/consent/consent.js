Page({
  data: { version:'', sections:[], failed:false },

  onLoad() { this.load(); },

  load() {
    this.setData({ failed:false });
    const fail = () => this.setData({ failed:true });
    wx.request({
      url: getApp().globalData.apiBaseUrl + '/auth/child-rules', timeout:6000,
      success: res => {
        const rules = res.data && res.data.response;
        if (res.statusCode !== 200 || !rules || !rules.version) return fail();
        this.setData({ version:rules.version, sections:rules.sections });
      },
      fail,
    });
  },

  agree() {
    if (!this.data.version) return;
    wx.redirectTo({ url: '/pages/login/register/register?consent=' + encodeURIComponent(this.data.version) });
  },

  decline() {
    wx.showToast({ title:'未创建账号，也没有收集信息', icon:'none' });
    wx.navigateBack();
  },
});
