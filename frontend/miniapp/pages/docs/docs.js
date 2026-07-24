// pages/docs/docs.js
const app = getApp();

Page({
    data: {
        docs: [],
        showCrawl: false,
        crawlUrl: '',
        hasError: false,
        errorMsg: ''
    },

    onLoad() {
        console.log('[docs] onLoad - API_BASE:', app.globalData.API_BASE);
        this.loadDocs();
    },

    onShow() {
        console.log('[docs] onShow');
        this.loadDocs();
    },

    loadDocs() {
        console.log('[docs] 加载文档列表...');
        app.request({
            url: '/api/documents',
            method: 'GET',
            showLoading: true,
            loadingText: '加载文档...'
        }).then((data) => {
            const docs = (data.documents || []).map(d => ({
                ...d,
                // 保留后端返回的 created_at，不再覆盖为当天日期
                created_at: d.created_at ? new Date(d.created_at).toLocaleDateString() : ''
            }));
            console.log('[docs] 解析后文档数:', docs.length);
            this.setData({
                docs,
                hasError: false,
                errorMsg: ''
            });
        }).catch((err) => {
            console.error('[docs] 加载失败:', err.message);
            this.setData({
                hasError: true,
                errorMsg: '文档列表加载失败，请检查网络连接'
            });
        });
    },

    chooseFile() {
        wx.chooseMessageFile({
            count: 1,
            type: 'file',
            extension: ['pdf', 'docx', 'xlsx', 'pptx', 'txt', 'md', 'csv'],
            success: (res) => {
                const file = res.tempFiles[0];
                this.uploadFile(file.path, file.name);
            },
            fail: () => {
                wx.showToast({ title: '未选择文件', icon: 'none' });
            }
        });
    },

    uploadFile(filePath, fileName) {
        app.uploadFile({
            url: '/api/documents/upload',
            filePath,
            name: 'file',
            formData: { title: fileName },
            showLoading: true
        }).then(() => {
            wx.showToast({ title: '上传成功', icon: 'success' });
            this.loadDocs();
        }).catch((err) => {
            console.error('[docs] 上传失败:', err.message);
        });
    },

    onDeleteDoc(e) {
        const id = e.currentTarget.dataset.id;
        const title = e.currentTarget.dataset.title;
        wx.showModal({
            title: '确认删除',
            content: `确定删除"${title}"吗？`,
            success: (res) => {
                if (res.confirm) {
                    app.request({
                        url: `/api/documents/${id}`,
                        method: 'DELETE',
                        showLoading: true,
                        loadingText: '删除中...'
                    }).then(() => {
                        wx.showToast({ title: '已删除', icon: 'success' });
                        this.loadDocs();
                    }).catch((err) => {
                        console.error('[docs] 删除失败:', err.message);
                    });
                }
            }
        });
    },

    onCrawlInput(e) {
        this.setData({ crawlUrl: e.detail.value });
    },

    toggleCrawl() {
        this.setData({ showCrawl: !this.data.showCrawl });
    },

    doCrawl() {
        const url = this.data.crawlUrl.trim();
        if (!url) {
            wx.showToast({ title: '请输入网址', icon: 'none' });
            return;
        }
        app.request({
            url: '/api/crawl',
            method: 'POST',
            data: { url },
            showLoading: true,
            loadingText: '爬取中...'
        }).then((res) => {
            wx.showToast({ title: '爬取成功: ' + res.title, icon: 'success' });
            this.setData({ showCrawl: false, crawlUrl: '' });
            this.loadDocs();
        }).catch((err) => {
            console.error('[docs] 爬取失败:', err.message);
        });
    },

    // 重新加载
    onRefresh() {
        this.setData({ hasError: false, errorMsg: '' });
        this.loadDocs();
    }
});
