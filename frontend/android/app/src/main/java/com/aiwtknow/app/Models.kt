package com.aiwtknow.app

data class DocumentItem(
    val docId: String,
    val title: String,
    val source: String,
    val chunkCount: Int,
)

data class SourceItem(
    val title: String,
    val docId: String,
    val chunkIndex: Int,
)

data class ChatMessage(
    val role: String,
    val content: String,
    val sources: List<SourceItem> = emptyList(),
)

enum class ChatMode {
    RAG,
    FILE,
}

enum class AppTab {
    CHAT,
    DOCUMENTS,
}

data class AppUiState(
    val selectedTab: AppTab = AppTab.CHAT,
    val chatMode: ChatMode = ChatMode.RAG,
    val documents: List<DocumentItem> = emptyList(),
    val messages: List<ChatMessage> = emptyList(),
    val question: String = "",
    val currentSessionId: String = "",
    val currentDocId: String = "",
    val currentDocTitle: String = "",
    val showDocumentPicker: Boolean = false,
    val showCrawl: Boolean = false,
    val crawlUrl: String = "",
    val isBusy: Boolean = false,
    val busyLabel: String = "加载中...",
    val isStreaming: Boolean = false,
    val errorMessage: String? = null,
    val notice: String? = null,
)
