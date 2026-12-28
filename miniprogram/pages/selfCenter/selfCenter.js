const app = getApp();
const apiBaseUrl = app.globalData.apiBaseUrl;
const TIME_CHART_COLORS = ['#5ec8e5', '#f4a652', '#8fcf8f', '#a98de8', '#f18b9c'];

function request(options) {
  return new Promise((resolve, reject) => {
    wx.request({
      ...options,
      success: resolve,
      fail: reject,
    });
  });
}

const EMPTY_PIE_RING_STYLE = 'background-color: #e8f2f4; background-image: none;';

function buildPieChartState(moduleTimes) {
  const items = (moduleTimes || []).filter((item) => Number(item.minutes) > 0);
  const total = items.reduce((sum, item) => sum + Number(item.minutes), 0);

  if (!total) {
    return {
      hasData: false,
      ringStyle: EMPTY_PIE_RING_STYLE,
    };
  }

  if (items.length === 1) {
    return {
      hasData: true,
      ringStyle: `background-color: ${items[0].color}; background-image: none;`,
    };
  }

  let currentDeg = 0;
  const stops = [];
  items.forEach((item, index) => {
    const startDeg = currentDeg;
    const endDeg = index === items.length - 1
      ? 360
      : currentDeg + (Number(item.minutes) / total) * 360;
    stops.push(`${item.color} ${startDeg.toFixed(2)}deg`);
    stops.push(`${item.color} ${endDeg.toFixed(2)}deg`);
    currentDeg = endDeg;
  });

  return {
    hasData: true,
    ringStyle: `background-color: ${items[0].color}; background-image: conic-gradient(${stops.join(', ')});`,
  };
}

const GENDERS = ['', 'male', 'female'];
const PAGE_SIZE = 5;
function paginate(rows = [], page, key) {
  const pages = Math.ceil(rows.length / PAGE_SIZE);
  const current = Math.max(1, Math.min(page, pages));
  const start = (current - 1) * PAGE_SIZE;
  return {
    [key + 's']:rows.slice(start, start + PAGE_SIZE),
    [key + 'Page']:current, [key + 'Pages']:pages, [key + 'Total']:rows.length
  };
}
Page({
  data: {
    verified: false,
    verifiedAt: 0,
    challenge: null,
    challengeAnswer: '',
    profile: {},
    settings: {},
    summary: {},
    module_times: [],
    timeChartData: [],
    pieRingStyle: EMPTY_PIE_RING_STYLE,
    pieHasData: false,
    logs: [], logPage:1, logPages:0, logTotal:0,
    events: [], eventPage:1, eventPages:0, eventTotal:0,
    suggestions: [],
    genderOptions: ['未填写', '男孩', '女孩'],
    genderIndex: 0,
    passwordForm: {
      oldPassword: '',
      newPassword: '',
    },
    saving: false,
  },

  onLoad() {
    this.loadChallenge();
  },

  onShow() {
    if (this.data.verified && Date.now() - this.data.verifiedAt > 30 * 60 * 1000) {
      this.lockParentCenter();
    }
  },

  onUnload() {
    if (this.idleTimer) clearTimeout(this.idleTimer);
  },

  markActivity() {
    if (!this.data.verified) return;
    if (this.idleTimer) clearTimeout(this.idleTimer);
    this.idleTimer = setTimeout(() => {
      this.lockParentCenter();
      wx.showToast({ title: '家长中心已锁定，请重新验证', icon: 'none' });
    }, 10 * 60 * 1000);
  },

  getPhoneNumber() {
    const user = app.globalData.userInfo;
    return user && user.userPhone ? user.userPhone : '';
  },

  loadChallenge() {
    request({
      url: `${apiBaseUrl}/parent/challenge`,
      method: 'POST',
      data: { phone_number: this.getPhoneNumber() },
    }).then((res) => {
      if (res.statusCode === 200 && res.data.response && res.data.response.challenge) {
        this.setData({ challenge: res.data.response.challenge, challengeAnswer: '' });
      } else {
        wx.showToast({ title: (res.data && res.data.response && res.data.response.message) || '无法获取验证题', icon: 'none' });
      }
    }).catch(() => {
      wx.showToast({ title: '连接失败，请稍后重试', icon: 'none' });
    });
  },

  onChallengeInput(event) {
    this.setData({ challengeAnswer: event.detail.value });
  },

  verifyParent() {
    if (!this.data.challenge || !this.data.challengeAnswer.trim()) {
      wx.showToast({ title: '请输入验证答案', icon: 'none' });
      return;
    }
    request({
      url: `${apiBaseUrl}/parent/verify`,
      method: 'POST',
      data: {
        phone_number: this.getPhoneNumber(),
        challenge_id: this.data.challenge.id,
        answer: this.data.challengeAnswer.trim(),
      },
    }).then((res) => {
      const response = res.data && res.data.response;
      if (res.statusCode !== 200 || !response || !response.token) {
        wx.showToast({ title: (response && response.message) || '验证失败', icon: 'none' });
        return;
      }
      this.parentToken = response.token;
      this.setData({ verified: true, verifiedAt: Date.now() });
      this.markActivity();
      this.loadOverview();
    }).catch(() => {
      wx.showToast({ title: '验证请求失败，请稍后重试', icon: 'none' });
    });
  },

  lockParentCenter() {
    if (this.idleTimer) clearTimeout(this.idleTimer);
    this.parentToken = '';
    this.footprints = [];
    this.studyLogs = [];
    this.setData({
      events: [], logs: [], logPage:1, logPages:0, logTotal:0, eventPage:1, eventPages:0, eventTotal:0,
      verified: false,
      verifiedAt: 0,
      challenge: null,
      challengeAnswer: '',
      timeChartData: [],
      pieRingStyle: EMPTY_PIE_RING_STYLE,
      pieHasData: false,
    });
    this.loadChallenge();
  },

  requestParent(options) {
    this.markActivity();
    return request({
      ...options,
      header: {
        ...(options.header || {}),
        Authorization: `Bearer ${this.parentToken}`,
      },
    });
  },

  showEvents(page) {
    this.setData(paginate(this.footprints, page, 'event'));
  },
  turnLogs(e) {
    if (!this.data.verified) return;
    this.setData(paginate(this.studyLogs, this.data.logPage + Number(e.currentTarget.dataset.step), 'log'));
  },
  turnEvents(e) {
    if (this.data.verified) this.showEvents(this.data.eventPage + Number(e.currentTarget.dataset.step));
  },
  loadOverview() {
    const token = this.parentToken;
    this.requestParent({
      url: `${apiBaseUrl}/parent/overview`,
      method: 'GET',
    }).then((res) => {
      if (res.statusCode === 401) {
        this.lockParentCenter();
        return;
      }
      const response = res.data && res.data.response;
      if (res.statusCode !== 200 || !response) {
        wx.showToast({ title: (response && response.message) || '加载失败', icon: 'none' });
        return;
      }
      const moduleTimes = (response.module_times || []).map((item, index) => ({
        ...item,
        color: TIME_CHART_COLORS[index % TIME_CHART_COLORS.length],
      }));
      if (!this.data.verified || token !== this.parentToken) return;
      this.footprints = response.events || [];
      this.studyLogs = response.logs || [];
      const chartState = buildPieChartState(moduleTimes);
      this.setData({
        profile: response.profile,
        settings: response.settings,
        summary: response.summary,
        module_times: moduleTimes,
        timeChartData: moduleTimes,
        pieRingStyle: chartState.ringStyle,
        pieHasData: chartState.hasData,
        ...paginate(this.footprints, 1, 'event'),
        ...paginate(this.studyLogs, 1, 'log'),
        suggestions: response.suggestions || [],
      });
      this.showGender(response.profile.child_gender);
    }).catch(() => {
      wx.showToast({ title: '加载失败，请检查网络', icon: 'none' });
    });
  },

  onProfileInput(event) {
    const field = event.currentTarget.dataset.field;
    this.setData({ [`profile.${field}`]: event.detail.value });
  },

  showGender(gender) {
    this.setData({ genderIndex: Math.max(0, GENDERS.indexOf(gender)) });
  },

  onGenderChange(event) {
    const genderIndex = Number(event.detail.value);
    this.setData({
      genderIndex,
      'profile.child_gender': GENDERS[genderIndex],
    });
  },

  onBirthdateChange(event) {
    this.setData({ 'profile.child_birthdate': event.detail.value });
  },

  saveProfile() {
    this.setData({ saving: true });
    this.requestParent({
      url: `${apiBaseUrl}/parent/profile`,
      method: 'PATCH',
      data: {
        username: this.data.profile.username,
        child_gender: this.data.profile.child_gender,
        child_birthdate: this.data.profile.child_birthdate,
      },
    }).then((res) => {
      const response = res.data && res.data.response;
      if (res.statusCode === 200 && response && response.profile) {
        this.setData({ profile: response.profile });
        wx.showToast({ title: '账号信息已保存', icon: 'success' });
      } else {
        wx.showToast({ title: (response && response.message) || '保存失败', icon: 'none' });
      }
    }).catch(() => {
      wx.showToast({ title: '保存失败，请稍后重试', icon: 'none' });
    }).finally(() => this.setData({ saving: false }));
  },

  onPasswordInput(event) {
    const field = event.currentTarget.dataset.field;
    this.setData({ [`passwordForm.${field}`]: event.detail.value });
  },

  savePassword() {
    const form = this.data.passwordForm;
    this.requestParent({
      url: `${apiBaseUrl}/parent/password`,
      method: 'POST',
      data: { old_password: form.oldPassword, new_password: form.newPassword },
    }).then((res) => {
      const response = res.data && res.data.response;
      if (res.statusCode === 200) {
        this.setData({ 'passwordForm.oldPassword': '', 'passwordForm.newPassword': '' });
        wx.showToast({ title: '密码已更新', icon: 'success' });
      } else {
        wx.showToast({ title: (response && response.message) || '密码更新失败', icon: 'none' });
      }
    }).catch(() => wx.showToast({ title: '密码更新失败，请稍后重试', icon: 'none' }));
  },

  onSettingInput(event) {
    const field = event.currentTarget.dataset.field;
    this.setData({ [`settings.${field}`]: event.detail.value });
  },

  forgetDevice() {
    if (!this.data.verified) return;
    const key = wx.getStorageSync('child-device');
    wx.removeStorageSync('child-device');
    app.globalData.userInfo = app.globalData.studyToken = null;
    wx.request({ url: apiBaseUrl + '/auth/child-forget', method: 'POST',
      header: { 'X-Child-Device': key } });
    wx.reLaunch({ url: '/pages/index/index' });
  },

  clearDisabled() {
    this.setData({ 'settings.disabled_start': '', 'settings.disabled_end': '' });
  },

  onTimeChange(event) {
    const field = event.currentTarget.dataset.field;
    this.setData({ [`settings.${field}`]: event.detail.value });
  },

  saveSettings() {
    this.requestParent({
      url: `${apiBaseUrl}/parent/settings`,
      method: 'PATCH',
      data: {
        daily_limit_minutes: Number(this.data.settings.daily_limit_minutes),
        max_continuous_minutes: Number(this.data.settings.max_continuous_minutes),
        disabled_start: this.data.settings.disabled_start || '',
        disabled_end: this.data.settings.disabled_end || '',
      },
    }).then((res) => {
      const response = res.data && res.data.response;
      if (res.statusCode === 200 && response && response.settings) {
        this.setData({ settings: response.settings });
        wx.showToast({ title: '学习设置已保存', icon: 'success' });
      } else {
        wx.showToast({ title: (response && response.message) || '保存失败', icon: 'none' });
      }
    }).catch(() => wx.showToast({ title: '保存失败，请稍后重试', icon: 'none' }));
  },

  exportReport() {
    this.markActivity();
    wx.showLoading({ title: '生成报告中', mask: true });
    wx.downloadFile({
      url: `${apiBaseUrl}/parent/report.pdf`,
      header: { Authorization: `Bearer ${this.parentToken}` },
      success: (res) => {
        if (res.statusCode !== 200) {
          wx.showToast({ title: '报告生成失败', icon: 'none' });
          return;
        }
        wx.openDocument({
          filePath: res.tempFilePath,
          fileType: 'pdf',
          showMenu: true,
          fail: () => wx.showToast({ title: '报告已生成，请在文件管理中查看', icon: 'none' }),
        });
      },
      fail: () => wx.showToast({ title: '报告下载失败，请稍后重试', icon: 'none' }),
      complete: () => wx.hideLoading(),
    });
  },


});
