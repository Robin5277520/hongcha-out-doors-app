// pages/index/index.js
import { chat } from '../../utils/api.js';
import { parseContent } from '../../utils/format.js';

const STORAGE_KEY = 'conversations_data';
const MAX_CONVERSATIONS = 20;
const TOKEN_WARN = 50000;

function loadStorage() {
  const raw = wx.getStorageSync(STORAGE_KEY);
  if (raw) {
    try { return JSON.parse(raw); } catch (e) { /* ignore */ }
  }
  return { conversations: [], currentId: null };
}

function saveStorage(data) {
  wx.setStorageSync(STORAGE_KEY, JSON.stringify(data));
}

function generateId() {
  return Date.now() + '_' + Math.random().toString(36).substr(2, 8);
}

function estimateTokens(chatHistory) {
  let chars = 0;
  (chatHistory || []).forEach(function (m) {
    chars += (m.content || '').length;
  });
  return Math.ceil(chars / 2);
}

Page({
  data: {
    messages: [],
    inputValue: '',
    chatHistory: [],
    quickActions: ['出行规划', '查看天气', '打车', '附近推荐'],
    loading: false,
    location: null,
    scrollTop: 0,
    conversationId: '',
    showTokenWarning: false,
    tokenCount: 0
  },

  onLoad() {
    this._firstShow = true;
    const data = loadStorage();
    const cid = data.currentId;
    if (cid) {
      const conv = (data.conversations || []).find(function (c) { return c.id === cid; });
      if (conv) {
        this.setData({
          conversationId: cid,
          messages: conv.messages || [],
          chatHistory: conv.chatHistory || []
        });
        this.getUserLocation();
        this.checkTokenLimit();
        return;
      }
    }
    this.startNewConversation(data);
  },

  onShow() {
    if (this._firstShow) {
      this._firstShow = false;
      return;
    }
    // 从历史页返回时检查是否切换了对话
    const data = loadStorage();
    if (data.currentId !== this.data.conversationId) {
      if (data.currentId) {
        const conv = (data.conversations || []).find(function (c) { return c.id === data.currentId; });
        if (conv) {
          this.setData({
            conversationId: data.currentId,
            messages: conv.messages || [],
            chatHistory: conv.chatHistory || [],
            showTokenWarning: false
          });
          this.checkTokenLimit();
          return;
        }
      }
      // currentId 为 null → 新对话
      this.startNewConversation(data);
    }
  },

  startNewConversation(data) {
    const id = generateId();
    const store = data || loadStorage();
    store.currentId = id;
    saveStorage(store);
    this.setData({
      conversationId: id,
      messages: [],
      chatHistory: [],
      showTokenWarning: false,
      tokenCount: 0
    });
    this.getUserLocation();
    this.addMessage({
      type: 'text',
      role: 'assistant',
      content: '你好！我是你的智能出行助手。我可以帮你查询路线、天气，打开滴滴小程序打车，还能根据你的位置推荐附近信息。你想做什么？'
    });
  },

  saveConversation() {
    if (!this.data.conversationId) return;
    const data = loadStorage();
    const id = this.data.conversationId;
    let conv = (data.conversations || []).find(function (c) { return c.id === id; });

    const firstUser = (this.data.chatHistory || []).find(function (m) { return m.role === 'user'; });
    const title = firstUser ? firstUser.content.substring(0, 20) : '';

    const convData = {
      id: id,
      title: title,
      messages: this.data.messages,
      chatHistory: this.data.chatHistory,
      createdAt: conv ? conv.createdAt : Date.now(),
      updatedAt: Date.now()
    };

    if (conv) {
      data.conversations = data.conversations.map(function (c) { return c.id === id ? convData : c; });
    } else {
      data.conversations = (data.conversations || []);
      data.conversations.push(convData);
    }

    if (data.conversations.length > MAX_CONVERSATIONS) {
      data.conversations.sort(function (a, b) { return b.updatedAt - a.updatedAt; });
      data.conversations = data.conversations.slice(0, MAX_CONVERSATIONS);
    }

    saveStorage(data);
  },

  checkTokenLimit() {
    const tokens = estimateTokens(this.data.chatHistory);
    this.setData({
      tokenCount: tokens,
      showTokenWarning: tokens > TOKEN_WARN
    });
  },

  getUserLocation() {
    wx.getLocation({
      type: 'gcj02',
      success: (res) => {
        this.setData({
          location: { lat: res.latitude, lng: res.longitude }
        });
      },
      fail: function () {}
    });
  },

  addMessage(msg) {
    if (msg.type === 'text' && msg.role === 'assistant' && msg.content) {
      const segments = parseContent(msg.content);
      const imageUrls = [];
      segments.forEach(function (seg, i) {
        seg.idx = i;
        if (seg.type === 'image') {
          imageUrls.push(seg.url);
        }
      });
      msg = { type: msg.type, role: msg.role, content: msg.content, segments: segments, imageUrls: imageUrls };
    } else if (msg.type === 'text' && msg.content) {
      msg = { type: msg.type, role: msg.role, content: msg.content, segments: [{ type: 'text', text: msg.content, idx: 0 }] };
    }
    const messages = this.data.messages.concat(msg);
    this.setData({ messages: messages, scrollTop: 99999 });
  },

  onInputChange(e) {
    this.setData({ inputValue: e.detail.value });
  },

  async onSend() {
    const text = this.data.inputValue.trim();
    if (!text || this.data.loading) return;

    this.setData({ inputValue: '', loading: true });
    this.addMessage({ type: 'text', role: 'user', content: text });

    try {
      const res = await chat(text, this.data.chatHistory, this.data.location);
      this.handleResponse(res);
      this.data.chatHistory.push(
        { role: 'user', content: text },
        { role: 'assistant', content: res.content || res.description || JSON.stringify(res) }
      );
      this.saveConversation();
      this.checkTokenLimit();
    } catch (err) {
      const msg = err && err.message ? err.message : String(err || '未知错误');
      this.addMessage({
        type: 'text',
        role: 'assistant',
        content: '抱歉，请求出错：' + msg
      });
    } finally {
      this.setData({ loading: false });
    }
  },

  handleResponse(res) {
    if (res.type === 'action' && res.action === 'navigateToMiniProgram') {
      this.addMessage({
        type: 'text',
        role: 'assistant',
        content: res.description || '即将打开小程序'
      });
      const params = res.params;
      setTimeout(function () {
        wx.navigateToMiniProgram({
          appId: params.appId,
          path: params.path || '',
          extraData: params.extraData || {},
          success: function () {},
          fail: function (err) {
            wx.showToast({ title: '跳转失败', icon: 'none' });
          }
        });
      }, 500);
    } else {
      this.addMessage({
        type: 'text',
        role: 'assistant',
        content: res.content || '无返回内容'
      });
    }
  },

  onTapLink(e) {
    const url = e.currentTarget.dataset.url;
    if (url) {
      wx.navigateTo({
        url: '/pages/webview/webview?url=' + encodeURIComponent(url)
      });
    }
  },

  onPreviewImage(e) {
    const url = e.currentTarget.dataset.url;
    const urls = e.currentTarget.dataset.urls;
    if (url) {
      wx.previewImage({
        current: url,
        urls: urls && urls.length ? urls : [url]
      });
    }
  },

  onQuickAction(e) {
    const action = e.currentTarget.dataset.action;
    let text = '';
    switch (action) {
      case '出行规划':
        text = '帮我规划一次旅行';
        break;
      case '查看天气':
        text = '我想查看天气';
        break;
      case '打车':
        text = '我想打车';
        break;
      case '附近推荐':
        text = '我附近有什么好吃的或者好玩的地方';
        break;
    }
    this.setData({ inputValue: text });
    this.onSend();
  },

  onTapAction(e) {
    const params = e.currentTarget.dataset.action;
    if (!params) return;
    wx.navigateToMiniProgram({
      appId: params.appId,
      path: params.path || '',
      extraData: params.extraData || {},
      success: function () {},
      fail: function (err) {
        wx.showToast({ title: '跳转失败', icon: 'none' });
      }
    });
  },

  onNewChat() {
    if (this.data.loading) return;
    if (this.data.chatHistory.length > 0) {
      this.saveConversation();
    }
    const data = loadStorage();
    data.currentId = null;
    saveStorage(data);
    this.startNewConversation(data);
  },

  onOpenHistory() {
    wx.navigateTo({ url: '/pages/history/history' });
  }
});
