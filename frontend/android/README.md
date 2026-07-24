# AI 知识库 Android App

这是原微信小程序的原生 Android 版本，使用 Kotlin + Jetpack Compose 编写。它复用现有 FastAPI 接口，不需要修改后端协议。

## 已迁移能力

- 知识库问答与文件对话两种模式
- SSE 流式回答、Markdown 基础格式、思考状态和自动滚动
- 会话 ID、当前文档和聊天记录本地持久化（DataStore）
- Android 系统文件选择器上传 PDF / Word / Excel / PPT / TXT / Markdown / CSV
- 网页爬取、文档列表、分块数、来源标签和删除确认
- 网络错误、超时、空态、重试和加载遮罩

## 打开与运行

1. 用 Android Studio（JDK 17、Android SDK 35）打开本目录 `frontend/android/`。
2. 等待 Gradle 同步后运行 `app` 配置。
3. 真机调试时，把 `apiBaseUrl` 设置为运行 FastAPI 的电脑局域网地址：

   ```text
   # frontend/android/gradle.properties（或 Android Studio 的 Gradle 参数）
   apiBaseUrl=http://192.168.x.x:8000
   ```

   也可以命令行构建时传入：

   ```bash
   gradlew.bat assembleDebug -PapiBaseUrl=http://192.168.x.x:8000
   ```

默认地址是 `http://192.168.137.1:8000`，与原小程序的电脑热点调试地址一致。开发包已允许明文 HTTP；生产环境建议切换为 HTTPS，并关闭 `android:usesCleartextTraffic`。

如果使用 Android Emulator，通常应改为 `http://10.0.2.2:8000`；真机则填写电脑与手机可互通的局域网 IPv4 地址。

## 与后端的接口映射

| Android 功能 | API |
|---|---|
| 文档列表 | `GET /api/documents` |
| 文件上传 | `POST /api/documents/upload` |
| 文档删除 | `DELETE /api/documents/{doc_id}` |
| 网页爬取 | `POST /api/crawl` |
| 知识库流式问答 | `POST /api/chat/stream` |
| 文件流式问答 | `POST /api/chat/file/stream` |

当前工作区未安装 Android SDK/Gradle，因此只能完成源码级检查；在 Android Studio 中同步依赖即可进行真机或模拟器构建验证。
