const apiBaseUrl = getApp().globalData.apiBaseUrl;

// Shared by login, registration and password reset.
function authMessage(res) {
  const messages = {
    'Invalid credentials':'手机号或密码错误',
    'Verification code expired':'验证码已过期，请重新获取',
    'Verification code incorrect':'验证码错误',
    'Phone number not found':'请先获取验证码',
    'User with the provided phone number does not exist':'该手机号尚未注册',
    'Phone number already registered':'该手机号已注册',
    'New password cannot be the same as the old password':'新密码不能与原密码相同',
    'Too many attempts':'连续输错 5 次，请 10 分钟后再试',
    'Guardian consent required':'规则有更新，请返回重新阅读并同意',
  };
  const body = res.data && res.data.response;
  return messages[body && body.message] || '服务异常（' + res.statusCode + '）';
}

function sendVerificationCode(phoneNumber, callback) {
  if (!phoneNumber) {
    wx.showToast({
      title: '请输入手机号',
      icon: 'none',
      duration: 2000
    });
    return;
  }

  wx.request({
    url: `${apiBaseUrl}/auth/send_verification`,
    method: 'POST',
    data: {
      phone_number: phoneNumber
    },
    success: (res) => {
      if (res.statusCode === 200) {
        wx.showToast({
          title: '验证码已发送',
          icon: 'success',
          duration: 2000
        });
        // 执行回调，传递验证码
        callback(res.data.response.code);
        console.log(res.data.response.code)
      } else {
        wx.showToast({
          title: res.data.response.message,
          icon: 'none',
          duration: 2000
        });
      }
    },
    fail: (err) => {
      wx.showToast({
        title: '发送失败，请重试',
        icon: 'none',
        duration: 2000
      });
    }
  });
}
module.exports = {
  authMessage,
  sendVerificationCode
};