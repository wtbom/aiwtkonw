// app.js
App({
    globalData: {
        // 开发环境：微信开发者工具运行在宿主机上，后端暴露到宿主机 8000 端口
        // 真机调试需要改为电脑局域网 IP（与手机同一 WiFi）
        // 生产环境替换为实际域名，如 'https://api.example.com'
        API_BASE: 'http://192.168.159.136:8000',
        // 请求超时 15 秒（普通请求），流式请求 60 秒
        REQUEST_TIMEOUT: 15000,
        STREAM_TIMEOUT: 60000,
        // 是否开启调试日志
        DEBUG: true
    },

    /**
     * 根据环境自动选择 API_BASE
     */
    onLaunch() {
        const systemInfo = wx.getSystemInfoSync();

        // 开发者工具（模拟器）保持默认的 192.168.159.136 不变
        if (systemInfo.platform !== 'develop') {
            // 真机调试：Android / iOS 都需要与电脑同一网络
            // 电脑开热点时，手机连热点，IP 段通常是 192.168.136.x 或 10.0.0.x
            // 这里需要你手动改为电脑热点的 IPv4 地址
            // 运行 ipconfig → 找 "WLAN 适配器 以太网适配器 WLAN (热点)" 的 IPv4 地址
            this.globalData.API_BASE = 'http://192.168.137.1:8000'; // 电脑热点 IP
            console.log('[app] 真机调试模式, API_BASE:', this.globalData.API_BASE);
        }

        console.log('[app] 启动完成, API_BASE:', this.globalData.API_BASE);
        this.checkNetwork();
    },

    /**
     * 检查网络状态
     */
    checkNetwork() {
        wx.getNetworkType({
            success: (res) => {
                console.log('[app] 网络类型:', res.networkType);
                if (res.networkType === 'none') {
                    console.warn('[app] 当前无网络连接');
                }
            }
        });
    },

    /**
     * 封装 wx.request，统一处理超时、错误码、调试日志
     */
    request(options) {
        return new Promise((resolve, reject) => {
            const { url, method = 'GET', data, timeout, showLoading = false, loadingText = '加载中...' } = options;
            const fullUrl = url.startsWith('http') ? url : `${this.globalData.API_BASE}${url}`;

            if (this.globalData.DEBUG) {
                console.log(`[request] ${method} ${fullUrl}`, data ? JSON.stringify(data) : '');
            }

            let loadingShown = false;

            const requestArgs = {
                url: fullUrl,
                method,
                data,
                header: { 'Content-Type': 'application/json', ...(options.header || {}) },
                timeout: timeout || this.globalData.REQUEST_TIMEOUT,
                success: (res) => {
                    // 无论成功失败都要关闭 loading
                    if (loadingShown) wx.hideLoading();

                    if (this.globalData.DEBUG && res.statusCode >= 400) {
                        console.error(`[request] 响应错误 ${res.statusCode}:`, res.data);
                    }

                    if (res.statusCode >= 200 && res.statusCode < 300) {
                        resolve(res.data);
                    } else {
                        // 尝试从响应体中提取错误信息
                        const errorMsg = (res.data && (res.data.detail || res.data.message || res.data.error)) || `请求失败 (${res.statusCode})`;
                        wx.showToast({ title: String(errorMsg), icon: 'none', duration: 3000 });
                        reject(new Error(String(errorMsg)));
                    }
                },
                fail: (err) => {
                    // 请求失败也要关闭 loading（关键！否则页面永远卡在 loading）
                    if (loadingShown) wx.hideLoading();

                    console.error('[request] 请求失败:', err);
                    let errorMsg = '网络请求失败';
                    if (err.errMsg) {
                        if (err.errMsg.includes('timeout')) {
                            errorMsg = '请求超时，请检查网络';
                        } else if (err.errMsg.includes('fail') && !err.errMsg.includes('abort')) {
                            errorMsg = '网络连接失败，请检查网络或后端服务';
                        }
                    }
                    wx.showToast({ title: errorMsg, icon: 'none', duration: 3000 });
                    reject(new Error(errorMsg));
                }
            };

            if (showLoading) {
                wx.showLoading({ title: loadingText, mask: true });
                loadingShown = true;
            }
            wx.request(requestArgs);
        });
    },

    /**
     * 封装 wx.uploadFile
     */
    uploadFile(options) {
        return new Promise((resolve, reject) => {
            const { url, filePath, name, formData, showLoading = false } = options;
            const fullUrl = url.startsWith('http') ? url : `${this.globalData.API_BASE}${url}`;

            if (this.globalData.DEBUG) {
                console.log('[upload] POST', fullUrl);
            }

            const uploadTask = wx.uploadFile({
                url: fullUrl,
                filePath,
                name,
                formData,
                header: { 'Content-Type': 'application/json' },
                success: (res) => {
                    try {
                        const data = JSON.parse(res.data);
                        if (res.statusCode >= 200 && res.statusCode < 300) {
                            resolve(data);
                        } else {
                            const errorMsg = (data.detail || data.message || '上传失败') + '';
                            wx.showToast({ title: errorMsg, icon: 'none', duration: 3000 });
                            reject(new Error(errorMsg));
                        }
                    } catch (e) {
                        console.error('[upload] 响应解析失败:', res.data);
                        wx.showToast({ title: '上传响应异常', icon: 'none' });
                        reject(new Error('上传响应异常'));
                    }
                },
                fail: (err) => {
                    console.error('[upload] 上传失败:', err);
                    wx.showToast({ title: '上传失败，请重试', icon: 'none' });
                    reject(new Error('上传失败'));
                }
            });

            if (showLoading) {
                wx.showLoading({ title: '上传中...', mask: true });
                uploadTask.onProgressUpdate((res) => {
                    if (res.progress >= 100) {
                        wx.hideLoading();
                    }
                });
            }

            uploadTask.onProgressUpdate && uploadTask.onProgressUpdate((res) => {});
        });
    }
});
