package com.aiwtknow.app

import android.app.Application
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import org.json.JSONObject
import java.net.ConnectException
import java.net.SocketTimeoutException
import java.net.UnknownHostException

class MainViewModel(application: Application) : AndroidViewModel(application) {
    private val api = ApiClient(BuildConfig.API_BASE_URL)
    private val store = LocalStore(application)
    private val _uiState = MutableStateFlow(AppUiState())
    val uiState: StateFlow<AppUiState> = _uiState.asStateFlow()

    init {
        viewModelScope.launch {
            val sessionId = store.readSessionId().ifBlank { "sess_${System.currentTimeMillis()}" }
            val docId = store.readDocId()
            val messages = store.readMessages()
            _uiState.update { it.copy(currentSessionId = sessionId, currentDocId = docId, messages = messages) }
            store.saveSession(sessionId, docId)
            refreshDocuments(silent = true)
        }
    }

    fun selectTab(tab: AppTab) = _uiState.update { it.copy(selectedTab = tab) }

    fun setChatMode(mode: ChatMode) {
        viewModelScope.launch { store.clearConversation() }
        _uiState.update {
            it.copy(
                chatMode = mode,
                messages = emptyList(),
                currentSessionId = "sess_${System.currentTimeMillis()}",
                currentDocId = "",
                currentDocTitle = "",
                question = "",
                errorMessage = null,
            )
        }
    }

    fun setQuestion(value: String) = _uiState.update { it.copy(question = value) }

    fun refreshDocuments(silent: Boolean = false) {
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    isBusy = !silent,
                    busyLabel = "加载文档...",
                    errorMessage = null,
                )
            }
            runCatching { api.listDocuments() }
                .onSuccess { docs ->
                    _uiState.update { current ->
                        val selectedTitle = docs.firstOrNull { it.docId == current.currentDocId }?.title.orEmpty()
                        current.copy(
                            documents = docs,
                            currentDocTitle = current.currentDocTitle.ifBlank { selectedTitle },
                            isBusy = false,
                            errorMessage = null,
                        )
                    }
                }
                .onFailure { error ->
                    _uiState.update {
                        it.copy(
                            isBusy = false,
                            errorMessage = error.userMessage("文档列表加载失败，请检查网络连接"),
                        )
                    }
                }
        }
    }

    fun showDocumentPicker() = _uiState.update { it.copy(showDocumentPicker = true) }

    fun hideDocumentPicker() = _uiState.update { it.copy(showDocumentPicker = false) }

    fun selectDocument(document: DocumentItem) {
        val newSession = "sess_${System.currentTimeMillis()}"
        _uiState.update {
            it.copy(
                showDocumentPicker = false,
                currentDocId = document.docId,
                currentDocTitle = document.title,
                currentSessionId = newSession,
                messages = emptyList(),
                question = "",
            )
        }
        viewModelScope.launch {
            store.saveSession(newSession, document.docId)
            store.saveMessages(emptyList())
        }
    }

    fun newSession() {
        val newSession = "sess_${System.currentTimeMillis()}"
        _uiState.update {
            it.copy(
                currentSessionId = newSession,
                messages = emptyList(),
                question = "",
            )
        }
        viewModelScope.launch {
            store.saveSession(newSession, _uiState.value.currentDocId)
            store.saveMessages(emptyList())
        }
        showNotice("已创建新会话")
    }

    fun clearHistory() {
        _uiState.update { it.copy(messages = emptyList()) }
        viewModelScope.launch { store.saveMessages(emptyList()) }
        showNotice("已清空当前对话")
    }

    fun sendQuestion() {
        val state = _uiState.value
        val question = state.question.trim()
        if (question.isBlank() || state.isStreaming) return
        if (state.chatMode == ChatMode.FILE && state.currentDocId.isBlank()) {
            showDocumentPicker()
            return
        }

        val assistantIndex = state.messages.size + 1
        val userMessage = ChatMessage(role = "user", content = question)
        val assistantMessage = ChatMessage(role = "assistant", content = "")
        _uiState.update {
            it.copy(
                messages = it.messages + userMessage + assistantMessage,
                question = "",
                isStreaming = true,
                errorMessage = null,
            )
        }

        viewModelScope.launch {
            val latest = _uiState.value
            val payload = JSONObject()
                .put("question", question)
                .put("doc_id", latest.currentDocId.ifBlank { JSONObject.NULL })
            val path = if (latest.chatMode == ChatMode.FILE) "/api/chat/file/stream" else "/api/chat/stream"
            if (latest.chatMode == ChatMode.FILE) {
                payload.put("session_id", latest.currentSessionId)
            }

            runCatching {
                api.streamChat(path, payload) { delta ->
                    _uiState.update { current ->
                        if (assistantIndex >= current.messages.size) return@update current
                        val messages = current.messages.toMutableList()
                        val previous = messages[assistantIndex]
                        messages[assistantIndex] = previous.copy(content = previous.content + delta)
                        current.copy(messages = messages)
                    }
                }
            }.onFailure { error ->
                _uiState.update { current ->
                    if (assistantIndex >= current.messages.size) return@update current
                    val messages = current.messages.toMutableList()
                    messages[assistantIndex] = messages[assistantIndex].copy(
                        content = error.userMessage("请求失败，请检查网络连接"),
                    )
                    current.copy(messages = messages)
                }
            }

            _uiState.update { current ->
                if (assistantIndex < current.messages.size && current.messages[assistantIndex].content.isBlank()) {
                    val messages = current.messages.toMutableList()
                    messages[assistantIndex] = messages[assistantIndex].copy(content = "服务未返回回答，请稍后重试")
                    current.copy(messages = messages, isStreaming = false)
                } else {
                    current.copy(isStreaming = false)
                }
            }
            store.saveMessages(_uiState.value.messages.filter { it.content.isNotBlank() })
        }
    }

    fun uploadDocument(uri: Uri, title: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(isBusy = true, busyLabel = "上传中...", errorMessage = null) }
            runCatching { api.uploadDocument(getApplication<Application>().contentResolver, uri, title) }
                .onSuccess {
                    _uiState.update { it.copy(isBusy = false) }
                    showNotice("上传成功")
                    refreshDocuments(silent = true)
                }
                .onFailure { error ->
                    _uiState.update { it.copy(isBusy = false, errorMessage = error.userMessage("上传失败，请重试")) }
                }
        }
    }

    fun deleteDocument(document: DocumentItem) {
        viewModelScope.launch {
            _uiState.update { it.copy(isBusy = true, busyLabel = "删除中...", errorMessage = null) }
            runCatching { api.deleteDocument(document.docId) }
                .onSuccess {
                    _uiState.update { it.copy(isBusy = false) }
                    showNotice("已删除：${document.title}")
                    refreshDocuments(silent = true)
                }
                .onFailure { error ->
                    _uiState.update { it.copy(isBusy = false, errorMessage = error.userMessage("删除失败，请重试")) }
                }
        }
    }

    fun setCrawlUrl(value: String) = _uiState.update { it.copy(crawlUrl = value) }

    fun toggleCrawl() = _uiState.update { it.copy(showCrawl = !it.showCrawl) }

    fun crawl() {
        val url = _uiState.value.crawlUrl.trim()
        if (url.isBlank()) {
            showNotice("请输入网址")
            return
        }
        viewModelScope.launch {
            _uiState.update { it.copy(isBusy = true, busyLabel = "爬取中...", errorMessage = null) }
            runCatching { api.crawl(url) }
                .onSuccess { title ->
                    _uiState.update { it.copy(isBusy = false, showCrawl = false, crawlUrl = "") }
                    showNotice("爬取成功：$title")
                    refreshDocuments(silent = true)
                }
                .onFailure { error ->
                    _uiState.update { it.copy(isBusy = false, errorMessage = error.userMessage("爬取失败，请检查网址或网络")) }
                }
        }
    }

    fun clearError() = _uiState.update { it.copy(errorMessage = null) }

    fun clearNotice() = _uiState.update { it.copy(notice = null) }

    private fun showNotice(message: String) = _uiState.update { it.copy(notice = message) }
}

private fun Throwable.userMessage(fallback: String): String = when (this) {
    is SocketTimeoutException -> "请求超时，请检查网络"
    is UnknownHostException, is ConnectException -> "网络连接失败，请检查网络或后端服务"
    is ApiException -> message?.takeIf { it.isNotBlank() } ?: fallback
    else -> message?.takeIf { it.isNotBlank() } ?: fallback
}
