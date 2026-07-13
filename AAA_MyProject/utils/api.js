const app = getApp();

export function chat(message, chatHistory = [], location = null) {
  return new Promise((resolve, reject) => {
    const data = {
      message,
      chat_history: chatHistory
    };
    if (location && location.lat && location.lng) {
      data.location = location;
    }
    wx.request({
      url: `${app.globalData.apiBaseUrl}/chat`,
      method: 'POST',
      header: {
        'Content-Type': 'application/json'
      },
      data: data,
      success: (res) => {
        if (res.statusCode === 200) {
          resolve(res.data);
        } else {
          reject(new Error(res.data?.detail || '请求失败'));
        }
      },
      fail: (err) => {
        reject(new Error(err.errMsg || '网络请求失败'));
      }
    });
  });
}
