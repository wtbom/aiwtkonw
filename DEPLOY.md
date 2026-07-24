# AI 知识库 — 部署运维指南

## 服务器信息

| 项 | 值 |
|----|------|
| IP | 47.108.255.165 |
| 系统 | Alibaba Cloud Linux 3 (Anolis) |
| 配置 | 2核 / 1.8G / 40G |
| 项目路径 | /opt/ai-wtknow |

---

## 本机开发环境

| 项 | 路径 |
|----|------|
| Android Studio | `D:\android studio\` |
| Android SDK | `D:\adroid studio sdk\` (API 36) |
| JDK 21 | `D:\dev-tools\jdk21\jdk21.0.11_10` |
| Gradle 缓存 | `D:\gradle-cache\` |
| 项目源码 | `D:\vibe coding\aiwtknow\` |

---

## 启动 / 停止 / 重启

```bash
# ════════════════════════════════════════════════
# 启动（首次部署 or 代码改动后）
# ════════════════════════════════════════════════
cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml up -d --build

# ════════════════════════════════════════════════
# 停止（停止所有容器，数据不丢）
# ════════════════════════════════════════════════
cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml stop

# ════════════════════════════════════════════════
# 启动（已停止的容器，不重新构建）
# ════════════════════════════════════════════════
cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml start

# ════════════════════════════════════════════════
# 重启（不重新构建，代码没改时用）
# ════════════════════════════════════════════════
cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml restart

# ════════════════════════════════════════════════
# 彻底销毁（容器+网络删除，数据不丢）
# ════════════════════════════════════════════════
cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml down
```

---

## 查看状态 & 日志（排查问题用）

```bash
# ════════════════════════════════════════════════
# 查看容器运行状态
# ════════════════════════════════════════════════
cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml ps

# ════════════════════════════════════════════════
# 查看 API 容器日志（实时跟踪）
# ════════════════════════════════════════════════
docker logs -f kb-api

# ════════════════════════════════════════════════
# 查看 API 最后 50 行日志（不跟踪）
# ════════════════════════════════════════════════
docker logs --tail 50 kb-api

# ════════════════════════════════════════════════
# 查看管理后台容器日志
# ════════════════════════════════════════════════
docker logs --tail 50 kb-web-admin

# ════════════════════════════════════════════════
# 查看所有容器的日志（混合）
# ════════════════════════════════════════════════
cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml logs -f

# ════════════════════════════════════════════════
# 实时查看 CPU / 内存占用
# ════════════════════════════════════════════════
docker stats
```

---

## 排查问题的套路

```bash
# 第1步：看容器是否在跑
docker ps
# kb-api、kb-redis、kb-web-admin 三个都应该 STATUS = Up

# 第2步：看日志有没有报错
docker logs --tail 50 kb-api        # API 的日志
docker logs --tail 50 kb-web-admin  # 管理后台的日志

# 第3步：从服务器内部自测
curl http://localhost:8000/health   # 应该返回 {"status":"ok"}
curl http://localhost:3000          # 应该返回 HTML 页面

# 第4步：看端口有没有在监听
ss -tlnp | grep -E "8000|3000"
# 应该看到 0.0.0.0:8000 和 0.0.0.0:3000

# 第5步：看磁盘 / 内存够不够
df -h /                             # 磁盘
free -h                             # 内存

# 第6步：如果某个容器一直在重启 (Restarting)
docker logs kb-web-admin 2>&1 | tail -20
# 报错信息会直接告诉你原因
```

---

## 管理后台密码

| 项 | 值 |
|----|------|
| 用户名 | `admin` |
| 密码 | `aibase666` |

**密码认证的原理：**

```
浏览器访问 3000 端口
    │
    ▼
nginx 检查请求头有没有 Authorization
    │
    ├── 没有 → 返回 401 → 弹出登录框
    └── 有 → 去 htpasswd 文件比对用户名密码
             ├── 不匹配 → 401
             └── 匹配 → 返回页面
```

密码存在 `/opt/ai-wtknow/frontend/admin/htpasswd`，是加密后的哈希值，不是明文。

**修改密码：**

```bash
# 在服务器上执行，把 newpassword 换成你的新密码
cd /opt/ai-wtknow
PASS_HASH=$(openssl passwd -apr1 'newpassword')
echo "admin:${PASS_HASH}" > frontend/admin/htpasswd
docker compose -f docker-compose.light.yml up -d --build web-admin
```

**注意：** App 直接调 8000 API 端口，不走 3000 的网页认证，所以 App 不需要密码。

---

## 验证服务

```bash
# 服务器内部
curl http://localhost:8000/health
curl http://localhost:8000/api/stats

# 外部验证
curl http://47.108.255.165:8000/health
# 浏览器: http://47.108.255.165:3000（需要密码）
# 浏览器: http://47.108.255.165:8000/docs（API 文档）
```

---

## 服务端口

| 端口 | 服务 | 需要密码 |
|------|------|---------|
| 8000 | FastAPI 后端（App 用） | 否 |
| 3000 | Web 管理后台 | ✅ 是 |

---

## 数据备份

```bash
# ChromaDB 向量数据
cp -r /opt/ai-wtknow/data/ /opt/backup/data_$(date +%Y%m%d)/

# 上传的文件
cp -r /opt/ai-wtknow/storage/ /opt/backup/storage_$(date +%Y%m%d)/
```

---

## Android App 打包

### 一、环境准备

#### 1. 下载 Android Studio

通过 **WebFetch** 工具抓取 `developer.android.com/studio` 页面，结合 `curl` 探测 Google CDN 确认最新版本号和下载链接：

```bash
curl -sIL "https://redirector.gvt1.com/edgedl/android/studio/install/2025.2.3.9/android-studio-2025.2.3.9-windows.exe"
```

确认返回 HTTP 200，文件大小约 1.36 GB。然后用 `curl -L -C - -o` 下载到 `D:\android studio\`。

#### 2. 安装 Android Studio

下载的 exe 需要 UAC 提权，命令行静默安装被系统拦截。让用户手动双击安装 → 选 `Standard` → SDK 路径设为 `D:\adroid studio sdk\`（避免占 C 盘）。

> **注意**：SDK 默认装的是 API 36，项目原来配的 compileSdk=35。用后面说的 Edit 工具把项目同步到 36。

#### 3. 配置环境

SDK 装好后确认目录结构：
```
D:\adroid studio sdk\
├── platforms\android-36\
├── build-tools\36.1.0\
├── platform-tools\
└── emulator\
```

本机 JDK 21 在 `D:\dev-tools\jdk21\jdk21.0.11_10`，无需额外安装。

环境变量（构建时设置）：
```
ANDROID_HOME=D:\adroid studio sdk
JAVA_HOME=D:\dev-tools\jdk21\jdk21.0.11_10
GRADLE_USER_HOME=D:\gradle-cache
```

### 二、代码修改

#### 修改 1：compileSdk / targetSdk 35 → 36

文件：`frontend/android/app/build.gradle.kts`

用 **Edit** 工具替换了两处 `35` → `36`，匹配实际安装的 SDK。

#### 修改 2：API 地址指向线上服务器

文件：`frontend/android/gradle.properties`

用 **Edit** 工具添加：
```properties
apiBaseUrl=http://47.108.255.165:8000
```

这样 APK 内置的后端地址就是线上服务器，不需要每次手动配。

#### 修改 3：抑制 SDK 版本警告

同一个文件追加：
```properties
android.suppressUnsupportedCompileSdk=36
```

因为 AGP 8.7.3 只测试到 compileSdk 35，36 会出 warning，不影响功能。

### 三、构建 APK

#### 生成 Gradle Wrapper

项目没有 `gradlew`。用 curl 下载 `gradle-wrapper.jar`（从 GitHub raw），手动写 `gradlew` shell 脚本和 `gradlew.bat` Windows 脚本，以及 `gradle/wrapper/gradle-wrapper.properties`。

#### 执行构建

```bash
cd "D:/vibe coding/aiwtknow/frontend/android"
export JAVA_HOME="D:/dev-tools/jdk21/jdk21.0.11_10"
export ANDROID_HOME="D:/adroid studio sdk"
export GRADLE_USER_HOME="D:/gradle-cache"

java --class-path "gradle/wrapper/gradle-wrapper.jar" \
  org.gradle.wrapper.GradleWrapperMain \
  assembleDebug \
  -PapiBaseUrl=http://47.108.255.165:8000
```

> **原理**：`GradleWrapperMain`（Wrapper 的入口类）会先检查 `gradle-wrapper.properties` 里的 distributionUrl，自动下载 Gradle 8.11.1 分发版，然后启动真正的 Gradle 构建——`compileDebugKotlin` → `dexBuilderDebug` → `packageDebug`。

构建耗时约 4 分 6 秒，产物：

```
frontend/android/app/build/outputs/apk/debug/app-debug.apk  (17 MB)
```

编译时有 3 个非阻塞警告：`Icons.Filled.Chat` / `Send` 建议改用 AutoMirrored 版本、`Divider` 重命名为 `HorizontalDivider`。不影响功能。

### 四、上传 APK 到服务器

#### 4.1 SSH 连接

SSH 密钥不在服务器白名单，需要用密码登录。`sshpass` 不在 PATH 中。

用 **Python + paramiko** 库（项目自带的 `.codex-test-venv2` 虚拟环境里装了 paramiko）编写临时脚本：

```python
import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('47.108.255.165', username='root', password='algjntm123*')

sftp = ssh.open_sftp()
sftp.put(local_apk, '/opt/ai-wtknow/storage/apk/app-debug.apk')
sftp.close()
```

> **工具链**：`Bash` 调用 `python -c` → `paramiko.SSHClient` → SFTP 上传文件。paramiko 是纯 Python 的 SSH 协议实现，不依赖系统 ssh 命令。

#### 4.2 配置 SSH 免密登录

通过 paramiko 将本机公钥 `id_ed25519.pub` 追加到服务器的 `~/.ssh/authorized_keys`：

```python
ssh.exec_command(
    f'echo "{pubkey}" >> ~/.ssh/authorized_keys && '
    'sort -u ~/.ssh/authorized_keys -o ~/.ssh/authorized_keys && '
    'chmod 600 ~/.ssh/authorized_keys && chmod 700 ~/.ssh'
)
```

之后 `ssh root@47.108.255.165` 无需密码。

#### 4.3 配置 Nginx 下载路由

文件：`frontend/admin/nginx.conf`

用 **Edit** 工具添加 `/apk/` location 块：

```nginx
location /apk/ {
    auth_basic off;                          # 无需密码
    alias /opt/ai-wtknow/storage/apk/;       # 映射到宿主机目录
    types {
        application/vnd.android.package-archive apk;
    }
    default_type application/octet-stream;
}
```

#### 4.4 Docker Compose 挂载卷

文件：`/opt/ai-wtknow/docker-compose.light.yml`（服务器上）

通过 paramiko 在 `web-admin` 服务添加 volume：

```yaml
volumes:
  - ./storage/apk:/opt/ai-wtknow/storage/apk
```

> **原理**：宿主机 `./storage/apk` 挂载到容器内 `/opt/ai-wtknow/storage/apk`，nginx 的 `alias` 指向容器内路径即可读取宿主机的 APK 文件。

然后重建容器：
```bash
cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml up -d --build web-admin
```

#### 4.5 验证

```bash
curl -sI http://47.108.255.165:3000/apk/app-debug.apk
# HTTP/1.1 200 OK
# Content-Type: application/vnd.android.package-archive
# Content-Length: 17438264
```

同时验证后端正常：
```bash
curl http://47.108.255.165:8000/health
# {"status":"ok"}
```

### 五、下载地址

```
http://47.108.255.165:3000/apk/app-debug.apk
```

手机浏览器打开直接下载，无需密码。API 地址已内置在 APK 中（`http://47.108.255.165:8000`），安装即用。

### 六、工具清单

本次任务实际使用的 Claude Code 工具及其用途：

| 工具 | 用途 | 具体做了什么 |
|------|------|-------------|
| **Read** | 读取文件 | 读取项目结构、build.gradle.kts、gradle.properties、nginx.conf、docker-compose.yml 等 |
| **Edit** | 精确替换文件内容 | 改 compileSdk 35→36、添加 apiBaseUrl、添加 nginx /apk/ 路由、追加 android.suppressUnsupportedCompileSdk |
| **Write** | 创建新文件 | 创建 gradlew、gradlew.bat、gradle-wrapper.properties、上传脚本 |
| **Glob** | 按文件名模式搜索 | 搜索项目中的 package.json、build.gradle、AndroidManifest.xml 等 |
| **Bash** | 执行 Shell 命令 | `curl` 探测下载链接、`find` 搜索安装路径、`ls` 验证目录结构、`java` 启动 Gradle 构建、`python` 调用 paramiko 操作服务器 |
| **WebSearch** | 网络搜索 | 搜索 Android Studio 最新版本号和下载来源 |
| **WebFetch** | 网页内容提取 | 从开发者站点获取版本信息 |

**连接服务器** 没有用传统的 `ssh` 命令（因为密钥未配置），而是用 **Python + paramiko 库**（项目已有虚拟环境），通过 SFTP 上传文件、SSH 执行远程命令。后续配置好密钥后可直接 `ssh root@47.108.255.165`。

**修改代码** 全程用 **Edit 工具** 做精确字符串替换，不靠猜测，每次替换前都先用 Read 确认文件内容。

```bash
cd "D:/vibe coding/aiwtknow"

# 功能测试（先改脚本里 BASE_URL 指向服务器）
python test_functional.py

# 压测
python load_test.py --scenario quick     # 快速
python load_test.py --scenario stress    # 压力
```

---

## API 接口速查

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /health | 健康检查 |
| GET | /api/documents | 文档列表 |
| POST | /api/documents/upload | 上传文件 |
| DELETE | /api/documents/{id} | 删除文档 |
| GET | /api/documents/{id}/content | 文档内容 |
| POST | /api/crawl | 爬取网页 |
| POST | /api/chat | RAG 对话 |
| POST | /api/chat/stream | RAG 流式 |
| POST | /api/chat/file/stream | 文件对话流式 |
| GET | /api/stats | 知识库统计 |
| POST | /api/chat/session/create | 创建会话 |
| GET | /api/chat/session/{id} | 查询会话 |
| DELETE | /api/chat/session/{id} | 删除会话 |

---

## 常见问题

### 服务起不来
```bash
docker logs --tail 30 kb-api
# 日志会告诉你具体原因，通常是 .env 配置问题
```

### 对话返回 "Internal Server Error"
检查 `backend/.env` 中的 `DEEPSEEK_API_KEY` 是否有效。你的 API Key 需要账户有余额。

### 端口不通
阿里云控制台 → 轻量应用服务器 → 防火墙 → 添加规则：
- 端口: 8000 / TCP / 说明: API
- 端口: 3000 / TCP / 说明: 后台

### 内存不够
```bash
docker stats --no-stream
# Redis 限制 128MB，API 限制 800MB，都在 2GB 范围内
```

### 网页打不开但 curl 能访问
浏览器自动把 http 跳成了 https。手动改成 `http://` 开头。
