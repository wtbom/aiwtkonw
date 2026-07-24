// pages/chat/chat.js
const app = getApp();

/**
 * 简易 Markdown → HTML 转换（适配小程序 rich-text）
 */
function markdownToHtml(md) {
    if (!md) return '';
    let html = md;

    // 转义 HTML 特殊字符
    html = html.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

    // 代码块 ```...```
    html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');

    // 行内代码
    html = html.replace(/`([^`]+)`/g, '<code style="background:#f0f0f0;padding:2rpx 8rpx;border-radius:6rpx;font-size:24rpx;">$1</code>');

    // 粗体 **text**
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

    // 斜体 *text*
    html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');

    // 有序列表
    html = html.replace(/^\d+\.\s+(.+)$/gm, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>\n?)+/g, '<ol>$&</ol>');

    // 无序列表 - 支持多种标记
    html = html.replace(/^[\-\*\+]\s+(.+)$/gm, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>');

    // 换行
    html = html.replace(/\n/g, '<br/>');

    return html;
}

Page({
    data: {
        messages: [],
        aiHtml: [],  // 每条 AI 消息对应的 HTML 内容
        question: '',
        loading: false,
        chatMode: 'rag', // 'rag' or 'file'
        currentSessionId: '',
        currentDocId: '',
        docs: [],
        showFileSelector: false,
        hasError: false,
        errorMsg: ''
    },

    onLoad() {
        console.log('[chat] onLoad - API_BASE:', app.globalData.API_BASE);
        this.initSession();
        this.loadDocs();
    },

    onShow() {
        console.log('[chat] onShow');
        setTimeout(() => {
            try {
                const savedMessages = wx.getStorageSync('chat_messages');
                if (savedMessages) {
                    const parsed = JSON.parse(savedMessages);
                    console.log('[chat] 恢复消息历史:', parsed.length, '条');
                    this.setData({ messages: parsed });
                    // 恢复 AI HTML
                    const aiHtml = [];
                    parsed.forEach((msg, i) => {
                        if (msg.role === 'ai') {
                            aiHtml[i] = markdownToHtml(msg.content);
                        }
                    });
                    this.setData({ aiHtml });
                }
            } catch(e) {
                console.error('[chat] 恢复消息历史失败:', e);
            }
            const savedSessionId = wx.getStorageSync('session_id');
            if (savedSessionId) {
                this.setData({ currentSessionId: savedSessionId });
            }
            const savedDocId = wx.getStorageSync('doc_id');
            if (savedDocId) {
                this.setData({ currentDocId: savedDocId });
            }
        }, 100);
    },

    initSession() {
        let sessionId = wx.getStorageSync('session_id');
        if (!sessionId) {
            sessionId = 'sess_' + Date.now();
            wx.setStorageSync('session_id', sessionId);
            console.log('[chat] 创建新 session:', sessionId);
        } else {
            console.log('[chat] 使用已有 session:', sessionId);
        }
        this.setData({ currentSessionId: sessionId });
    },

    loadDocs() {
        console.log('[chat] 加载文档列表...');
        app.request({
            url: '/api/documents',
            method: 'GET',
            showLoading: true,
            loadingText: '加载文档...'
        }).then((data) => {
            const docs = data.documents || [];
            console.log('[chat] 文档列表:', docs.length, '个');
            this.setData({
                docs,
                hasError: false,
                errorMsg: ''
            });
        }).catch((err) => {
            console.error('[chat] 加载文档失败:', err.message);
            this.setData({
                hasError: true,
                errorMsg: '文档列表加载失败，请检查网络连接'
            });
        });
    },

    onInput(e) {
        this.setData({ question: e.detail.value });
    },

    setChatMode(e) {
        const mode = e.currentTarget.dataset.mode;
        console.log('[chat] 切换模式:', mode);
        this.setData({
            chatMode: mode,
            messages: [],
            aiHtml: [],
            currentSessionId: '',
            currentDocId: ''
        });
        wx.removeStorageSync('session_id');
        wx.removeStorageSync('doc_id');
        wx.removeStorageSync('chat_messages');
    },

    newSession() {
        const sessionId = 'sess_' + Date.now();
        this.setData({
            currentSessionId: sessionId,
            currentDocId: '',
            messages: [],
            aiHtml: []
        });
        wx.setStorageSync('session_id', sessionId);
        wx.removeStorageSync('doc_id');
        wx.showToast({ title: '已创建新会话', icon: 'success' });
    },

    onSend() {
        const q = this.data.question.trim();
        if (!q || this.data.loading) return;

        this.setData({ hasError: false, errorMsg: '' });

        const msgs = [...this.data.messages];
        msgs.push({ role: 'user', content: q });
        this.setData({ messages: msgs, question: '', loading: true });

        msgs.push({ role: 'typing', content: '' });
        this.setData({ messages: msgs });

        if (this.data.chatMode === 'file' && !this.data.currentDocId) {
            this.setData({ showFileSelector: true });
            return;
        }

        if (this.data.chatMode === 'file') {
            this.sendFileChat(q);
        } else {
            this.sendRagChat(q);
        }
    },

    /**
     * 发送 RAG 对话
     * 小程序 wx.request.enableChunkedTransfer 是"假流式"——
     * success 回调只在连接关闭后才触发，数据一次性拿到。
     * 方案：收到完整回答后，用打字机动画逐步渲染。
     */
    sendRagChat(question) {
        const that = this;
        console.log('[chat] RAG 对话:', question);
        const filter = this.data.currentDocId || null;

        wx.request({
            url: `${app.globalData.API_BASE}/api/chat/stream`,
            method: 'POST',
            header: { 'Content-Type': 'application/json' },
            data: { question, doc_id: filter },
            enableChunkedTransfer: true,
            timeout: app.globalData.STREAM_TIMEOUT,
            success: (res) => {
                console.log('[chat] RAG 响应状态:', res.statusCode);

                if (res.statusCode !== 200) {
                    console.error('[chat] RAG 非 200 响应:', res.data);
                    that.handleRequestError('服务响应异常');
                    return;
                }

                const answer = that.parseSSE(res.data || '');
                console.log('[chat] RAG 解析结果:', answer);
                that.showAnswerWithTyping(answer, 'ai');
            },
            fail: (err) => {
                console.error('[chat] RAG 请求失败:', err);
                that.handleRequestError('网络请求失败');
            }
        });
    },

    /**
     * 发送文件对话
     */
    sendFileChat(question) {
        const that = this;
        console.log('[chat] 文件对话:', question);

        wx.request({
            url: `${app.globalData.API_BASE}/api/chat/file/stream`,
            method: 'POST',
            header: { 'Content-Type': 'application/json' },
            data: {
                question,
                session_id: that.data.currentSessionId,
                doc_id: that.data.currentDocId || null
            },
            enableChunkedTransfer: true,
            timeout: app.globalData.STREAM_TIMEOUT,
            success: (res) => {
                console.log('[chat] 文件对话响应状态:', res.statusCode);

                if (res.statusCode !== 200) {
                    console.error('[chat] 文件对话非 200 响应:', res.data);
                    that.handleRequestError('服务响应异常');
                    return;
                }

                const answer = that.parseSSE(res.data || '');
                console.log('[chat] 文件对话解析结果:', answer);
                that.showAnswerWithTyping(answer, 'ai');
            },
            fail: (err) => {
                console.error('[chat] 文件对话请求失败:', err);
                that.handleRequestError('网络请求失败');
            }
        });
    },

    /**
     * 打字机效果展示答案
     * 核心：只更新当前 AI 消息的 aiHtml[index]（索引路径），不重建整个数组
     * 避免频繁 setData 导致页面闪烁
     */
    showAnswerWithTyping(content, role) {
        const that = this;
        // 移除 typing 占位
        let msgs = that.data.messages.filter(m => m.role !== 'typing');

        // 添加空 AI 消息
        const aiMsgIndex = msgs.length;
        msgs.push({ role: role, content: '', sources: [] });
        const aiKey = 'aiHtml[' + aiMsgIndex + ']';
        that.setData({
            messages: msgs,
            [aiKey]: '',
            loading: false
        });

        if (!content) {
            return;
        }

        // 打字机速度：每 25ms 显示 2-3 个字符
        const charsPerTick = 3;
        let currentIndex = 0;
        const totalChars = content.length;

        function typeNext() {
            if (currentIndex >= totalChars) {
                // 完成：保存历史
                const finalMsgs = that.data.messages;
                if (finalMsgs[aiMsgIndex]) {
                    finalMsgs[aiMsgIndex].content = content;
                }
                that.saveHistory(finalMsgs);
                return;
            }

            currentIndex += charsPerTick;
            const partialContent = content.substring(0, currentIndex);
            const partialHtml = markdownToHtml(partialContent);

            const aiKey = 'aiHtml[' + aiMsgIndex + ']';
            // ✅ 关键：只更新单个消息的 aiHtml，用索引路径
            that.setData({
                [aiKey]: partialHtml
            });

            // 根据进度自适应速度
            let delay = 25;
            if (currentIndex > totalChars * 0.8) delay = 35;
            if (currentIndex > totalChars * 0.95) delay = 50;

            setTimeout(typeNext, delay);
        }

        typeNext();
    },

    /**
     * 统一的请求错误处理
     */
    handleRequestError(errorMsg) {
        const that = this;
        const msgs = that.data.messages.filter(m => m.role !== 'typing');
        msgs.push({ role: 'ai', content: errorMsg || '请求失败，请检查网络连接' });
        that.setData({ messages: msgs, loading: false });
    },

    /**
     * 解析 SSE 流式数据
     */
    parseSSE(rawData) {
        if (!rawData) return '';

        let answer = '';
        let lastDone = false;

        const blocks = rawData.split('\n\n');
        for (let i = 0; i < blocks.length; i++) {
            const block = blocks[i].trim();
            if (!block) continue;

            const lines = block.split('\n');
            for (let j = 0; j < lines.length; j++) {
                const line = lines[j].trim();
                if (!line.startsWith('data: ')) continue;

                const jsonStr = line.substring(6).trim();
                if (!jsonStr) continue;

                try {
                    const event = JSON.parse(jsonStr);
                    if (event.done) {
                        lastDone = true;
                        continue;
                    }
                    if (event.delta) {
                        answer += event.delta;
                    }
                } catch(e) {
                    console.warn('[chat] SSE 解析警告:', e.message, 'data:', jsonStr.substring(0, 50));
                }
            }

            if (lastDone) break;
        }

        return answer;
    },

    saveHistory(msgs) {
        try {
            wx.setStorageSync('chat_messages', JSON.stringify(msgs));
        } catch(e) {
            console.error('[chat] 保存历史失败:', e);
        }
    },

    onChooseFile() {
        const that = this;
        console.log('[chat] 选择文件, docs:', this.data.docs);
        if (!this.data.docs || this.data.docs.length === 0) {
            wx.showToast({ title: '暂无可用文件，请先上传', icon: 'none' });
            return;
        }
        wx.showActionSheet({
            itemList: this.data.docs.map(d => d.title),
            success: function(res) {
                const doc = that.data.docs[res.tapIndex];
                const newSessionId = 'sess_' + Date.now();
                console.log('[chat] 选择文件:', doc.title, 'doc_id:', doc.doc_id);
                that.setData({
                    currentDocId: doc.doc_id,
                    currentSessionId: newSessionId,
                    messages: [],
                    aiHtml: [],
                    showFileSelector: false
                });
                wx.setStorageSync('doc_id', doc.doc_id);
                wx.setStorageSync('session_id', newSessionId);
            },
            fail: function() {
                that.setData({ showFileSelector: false });
            }
        });
    },

    onClearHistory() {
        const that = this;
        wx.showModal({
            title: '确认清空',
            content: '确定要清空当前对话吗？',
            success: function(res) {
                if (res.confirm) {
                    that.setData({ messages: [], aiHtml: [] });
                    wx.removeStorageSync('chat_messages');
                }
            }
        });
    },

    onRefresh() {
        this.setData({ hasError: false, errorMsg: '' });
        this.loadDocs();
    }
});
