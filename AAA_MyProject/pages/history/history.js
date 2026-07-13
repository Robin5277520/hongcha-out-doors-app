const STORAGE_KEY = 'conversations_data';

function loadData() {
  const raw = wx.getStorageSync(STORAGE_KEY);
  if (raw) {
    try { return JSON.parse(raw); } catch (e) { /* ignore */ }
  }
  return { conversations: [], currentId: null };
}

function saveData(data) {
  wx.setStorageSync(STORAGE_KEY, JSON.stringify(data));
}

function formatTime(ts) {
  const d = new Date(ts);
  const pad = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

Page({
  data: {
    conversations: []
  },

  onShow() {
    this.loadList();
  },

  loadList() {
    const data = loadData();
    const list = (data.conversations || []).sort((a, b) => b.updatedAt - a.updatedAt);
    list.forEach(c => {
      c._formattedTime = formatTime(c.updatedAt);
      c.msgCount = (c.messages || []).length;
    });
    this.setData({ conversations: list });
  },

  onTapConversation(e) {
    const id = e.currentTarget.dataset.id;
    const data = loadData();
    data.currentId = id;
    saveData(data);
    wx.navigateBack();
  },

  onDeleteConversation(e) {
    const id = e.currentTarget.dataset.id;
    wx.showModal({
      title: '确认删除',
      content: '删除后无法恢复',
      success: (res) => {
        if (!res.confirm) return;
        const data = loadData();
        data.conversations = data.conversations.filter(c => c.id !== id);
        if (data.currentId === id) data.currentId = null;
        saveData(data);
        this.loadList();
      }
    });
  },

  onNewConversation() {
    const data = loadData();
    data.currentId = null;
    saveData(data);
    wx.navigateBack();
  }
});
