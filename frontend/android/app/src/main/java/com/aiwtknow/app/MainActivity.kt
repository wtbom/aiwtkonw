package com.aiwtknow.app

import android.os.Bundle
import android.provider.OpenableColumns
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.ArrowDropUp
import androidx.compose.material.icons.filled.Chat
import androidx.compose.material.icons.filled.CloudUpload
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Description
import androidx.compose.material.icons.filled.ErrorOutline
import androidx.compose.material.icons.filled.Language
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Send
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Divider
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel

private val PrimaryBlue = Color(0xFF1677FF)
private val PageBackground = Color(0xFFF5F7FB)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { KnowledgeBaseApp() }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun KnowledgeBaseApp(viewModel: MainViewModel = viewModel()) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val snackbarHostState = remember { SnackbarHostState() }

    LaunchedEffect(state.notice) {
        state.notice?.let {
            snackbarHostState.showSnackbar(it)
            viewModel.clearNotice()
        }
    }

    MaterialTheme(
        colorScheme = lightColorScheme(primary = PrimaryBlue, background = PageBackground),
    ) {
        Scaffold(
            modifier = Modifier.fillMaxSize(),
            containerColor = PageBackground,
            contentWindowInsets = WindowInsets.navigationBars,
            topBar = {
                TopAppBar(
                    title = { Text(if (state.selectedTab == AppTab.CHAT) "对话问答" else "我的文档") },
                    colors = TopAppBarDefaults.topAppBarColors(
                        containerColor = PrimaryBlue,
                        titleContentColor = Color.White,
                    ),
                )
            },
            bottomBar = {
                NavigationBar(containerColor = Color.White) {
                    NavigationBarItem(
                        selected = state.selectedTab == AppTab.CHAT,
                        onClick = { viewModel.selectTab(AppTab.CHAT) },
                        icon = { Icon(Icons.Default.Chat, contentDescription = "对话") },
                        label = { Text("对话") },
                    )
                    NavigationBarItem(
                        selected = state.selectedTab == AppTab.DOCUMENTS,
                        onClick = { viewModel.selectTab(AppTab.DOCUMENTS) },
                        icon = { Icon(Icons.Default.Description, contentDescription = "文档") },
                        label = { Text("文档") },
                    )
                }
            },
            snackbarHost = { SnackbarHost(snackbarHostState) },
        ) { padding ->
            Box(Modifier.fillMaxSize().padding(padding)) {
                if (state.selectedTab == AppTab.CHAT) {
                    ChatScreen(state, viewModel)
                } else {
                    DocumentsScreen(state, viewModel)
                }

                if (state.isBusy) {
                    BusyOverlay(state.busyLabel)
                }
            }
        }

        if (state.showDocumentPicker) {
            DocumentPickerDialog(state.documents, viewModel)
        }
    }
}

@Composable
private fun ChatScreen(state: AppUiState, viewModel: MainViewModel) {
    val listState = rememberLazyListState()
    LaunchedEffect(state.messages.size, state.isStreaming) {
        if (state.messages.isNotEmpty()) listState.animateScrollToItem(state.messages.lastIndex)
    }

    Column(Modifier.fillMaxSize().imePadding()) {
        Row(
            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            ModeButton(
                text = "📚 知识库问答",
                selected = state.chatMode == ChatMode.RAG,
                modifier = Modifier.weight(1f),
            ) { viewModel.setChatMode(ChatMode.RAG) }
            ModeButton(
                text = "📄 文件对话",
                selected = state.chatMode == ChatMode.FILE,
                modifier = Modifier.weight(1f),
            ) { viewModel.setChatMode(ChatMode.FILE) }
        }

        state.errorMessage?.let { ErrorCard(it) { viewModel.refreshDocuments() } }

        if (state.chatMode == ChatMode.FILE) {
            if (state.currentDocId.isBlank()) {
                Card(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                    colors = CardDefaults.cardColors(containerColor = Color.White),
                ) {
                    Row(
                        Modifier.fillMaxWidth().padding(14.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Text("请选择要对话的文件", color = Color.Gray)
                        Button(onClick = viewModel::showDocumentPicker) { Text("选择文件") }
                    }
                }
            } else {
                SessionBar(state, viewModel)
            }
        }

        LazyColumn(
            modifier = Modifier.weight(1f).fillMaxWidth().padding(horizontal = 16.dp),
            state = listState,
            verticalArrangement = Arrangement.spacedBy(12.dp),
            contentPadding = androidx.compose.foundation.layout.PaddingValues(vertical = 12.dp),
        ) {
            items(state.messages) { message ->
                ChatBubble(message, streaming = state.isStreaming && message == state.messages.lastOrNull())
            }
        }

        Row(
            modifier = Modifier.fillMaxWidth().background(Color.White).padding(12.dp),
            verticalAlignment = Alignment.Bottom,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            OutlinedTextField(
                value = state.question,
                onValueChange = viewModel::setQuestion,
                modifier = Modifier.weight(1f),
                placeholder = { Text("输入你的问题...") },
                enabled = !state.isStreaming,
                maxLines = 4,
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send),
                keyboardActions = KeyboardActions(onSend = { viewModel.sendQuestion() }),
            )
            IconButton(
                onClick = viewModel::sendQuestion,
                enabled = state.question.isNotBlank() && !state.isStreaming,
                modifier = Modifier.size(52.dp),
            ) {
                Icon(Icons.Default.Send, contentDescription = "发送", tint = PrimaryBlue)
            }
        }
    }
}

@Composable
private fun ModeButton(text: String, selected: Boolean, modifier: Modifier, onClick: () -> Unit) {
    if (selected) {
        Button(onClick = onClick, modifier = modifier) { Text(text) }
    } else {
        OutlinedButton(onClick = onClick, modifier = modifier) { Text(text, color = Color.DarkGray) }
    }
}

@Composable
private fun SessionBar(state: AppUiState, viewModel: MainViewModel) {
    Card(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
        colors = CardDefaults.cardColors(containerColor = Color(0xFFE6F4FF)),
    ) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Text("📄 ${state.currentDocTitle.ifBlank { "已选择文件" }}", color = PrimaryBlue, modifier = Modifier.weight(1f))
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                TextButton(onClick = viewModel::newSession) { Text("新建会话") }
                TextButton(onClick = viewModel::clearHistory) { Text("清空") }
            }
        }
    }
}

@Composable
private fun ChatBubble(message: ChatMessage, streaming: Boolean) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = if (message.role == "user") Arrangement.End else Arrangement.Start,
    ) {
        Surface(
            shape = RoundedCornerShape(18.dp),
            color = if (message.role == "user") PrimaryBlue else Color.White,
            shadowElevation = if (message.role == "user") 0.dp else 2.dp,
            modifier = Modifier.fillMaxWidth(0.82f),
        ) {
            Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
                if (message.role == "assistant" && message.content.isBlank() && streaming) {
                    Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                        repeat(3) { Dot() }
                    }
                } else {
                    MarkdownText(message.content, color = if (message.role == "user") Color.White else Color(0xFF222222))
                }
                if (message.sources.isNotEmpty()) {
                    Divider(Modifier.padding(vertical = 8.dp), color = Color(0xFFE8E8E8))
                    Text("📖 参考资料", style = MaterialTheme.typography.labelSmall, color = Color.Gray)
                    message.sources.forEachIndexed { index, source ->
                        AssistChip(
                            onClick = {},
                            label = { Text("${source.title} [${index + 1}]") },
                            modifier = Modifier.padding(top = 4.dp),
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun Dot() {
    Box(Modifier.size(9.dp).background(Color.Gray, RoundedCornerShape(50)))
}

@Composable
private fun MarkdownText(content: String, color: Color) {
    val display = remember(content) {
        content
            .replace(Regex("```[a-zA-Z0-9_-]*"), "")
            .replace("```", "")
            .replace("**", "")
            .replace("`", "")
    }
    Text(display, color = color, style = MaterialTheme.typography.bodyLarge)
}

@Composable
private fun DocumentsScreen(state: AppUiState, viewModel: MainViewModel) {
    val context = LocalContext.current
    val picker = androidx.activity.compose.rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocument(),
    ) { uri ->
        if (uri != null) {
            val title = queryDisplayName(context, uri)
            viewModel.uploadDocument(uri, title)
        }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp),
        contentPadding = androidx.compose.foundation.layout.PaddingValues(vertical = 16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Color.White)) {
                Column(Modifier.fillMaxWidth().padding(22.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Icon(Icons.Default.CloudUpload, contentDescription = null, tint = PrimaryBlue, modifier = Modifier.size(42.dp))
                    Spacer(Modifier.height(8.dp))
                    Text("上传文件到知识库", fontWeight = FontWeight.SemiBold)
                    Text("支持 PDF / Word / Excel / PPT / TXT / Markdown / CSV", color = Color.Gray, style = MaterialTheme.typography.bodySmall, textAlign = TextAlign.Center)
                    Spacer(Modifier.height(12.dp))
                    Button(onClick = { picker.launch(arrayOf("application/pdf", "text/plain", "text/markdown", "text/csv", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.openxmlformats-officedocument.presentationml.presentation")) }) {
                        Text("选择文件")
                    }
                }
            }
        }

        item {
            Card(colors = CardDefaults.cardColors(containerColor = Color.White)) {
                Column(Modifier.fillMaxWidth()) {
                    TextButton(onClick = viewModel::toggleCrawl, modifier = Modifier.fillMaxWidth()) {
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Default.Language, contentDescription = null, tint = PrimaryBlue)
                            Spacer(Modifier.width(8.dp))
                            Text("爬取网页", modifier = Modifier.weight(1f), textAlign = TextAlign.Start)
                            Icon(if (state.showCrawl) Icons.Default.ArrowDropUp else Icons.Default.ArrowDropDown, contentDescription = null)
                        }
                    }
                    if (state.showCrawl) {
                        Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 16.dp, bottom = 14.dp), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                            OutlinedTextField(
                                value = state.crawlUrl,
                                onValueChange = viewModel::setCrawlUrl,
                                modifier = Modifier.weight(1f),
                                singleLine = true,
                                placeholder = { Text("https://example.com") },
                            )
                            Button(onClick = viewModel::crawl) { Text("开始") }
                        }
                    }
                }
            }
        }

        item {
            state.errorMessage?.let { ErrorCard(it) { viewModel.refreshDocuments() } }
            Text("已有文档（${state.documents.size}）", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
        }

        if (state.documents.isEmpty()) {
            item {
                Card(colors = CardDefaults.cardColors(containerColor = Color.White)) {
                    Column(Modifier.fillMaxWidth().padding(34.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Text("📭", style = MaterialTheme.typography.displaySmall)
                        Spacer(Modifier.height(8.dp))
                        Text("暂无文档，请先上传文件或爬取网页", color = Color.Gray)
                    }
                }
            }
        } else {
            items(state.documents, key = { it.docId }) { document ->
                DocumentRow(document, viewModel)
            }
        }
    }
}

private fun queryDisplayName(context: android.content.Context, uri: android.net.Uri): String {
    context.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { cursor ->
        if (cursor.moveToFirst()) {
            val index = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            if (index >= 0) cursor.getString(index)?.takeIf { it.isNotBlank() }?.let { return it }
        }
    }
    return uri.lastPathSegment?.substringAfterLast('/').orEmpty().ifBlank { "未命名文件" }
}

@Composable
private fun DocumentRow(document: DocumentItem, viewModel: MainViewModel) {
    var showConfirm by remember { mutableStateOf(false) }
    Card(colors = CardDefaults.cardColors(containerColor = Color.White)) {
        Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Surface(color = if (document.source == "upload") Color(0xFFE6F4FF) else Color(0xFFF6FFED), shape = RoundedCornerShape(6.dp)) {
                        Text(if (document.source == "upload") "上传" else "爬取", modifier = Modifier.padding(horizontal = 7.dp, vertical = 3.dp), color = if (document.source == "upload") PrimaryBlue else Color(0xFF52A31A), style = MaterialTheme.typography.labelSmall)
                    }
                    Spacer(Modifier.width(8.dp))
                    Text(document.title, fontWeight = FontWeight.Medium)
                }
                Spacer(Modifier.height(5.dp))
                Text("${document.chunkCount} 个分块", color = Color.Gray, style = MaterialTheme.typography.bodySmall)
            }
            IconButton(onClick = { showConfirm = true }) {
                Icon(Icons.Default.Delete, contentDescription = "删除文档", tint = Color(0xFFFF4D4F))
            }
        }
    }
    if (showConfirm) {
        AlertDialog(
            onDismissRequest = { showConfirm = false },
            title = { Text("确认删除") },
            text = { Text("确定删除“${document.title}”吗？") },
            confirmButton = {
                TextButton(onClick = { showConfirm = false; viewModel.deleteDocument(document) }) { Text("删除", color = Color(0xFFFF4D4F)) }
            },
            dismissButton = { TextButton(onClick = { showConfirm = false }) { Text("取消") } },
        )
    }
}

@Composable
private fun DocumentPickerDialog(documents: List<DocumentItem>, viewModel: MainViewModel) {
    AlertDialog(
        onDismissRequest = viewModel::hideDocumentPicker,
        title = { Text("选择要对话的文件") },
        text = {
            if (documents.isEmpty()) {
                Text("暂无可用文件，请先到“文档”页上传。", color = Color.Gray)
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    documents.forEach { document ->
                        TextButton(onClick = { viewModel.selectDocument(document) }, modifier = Modifier.fillMaxWidth()) {
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Default.Description, contentDescription = null, tint = PrimaryBlue)
                                Spacer(Modifier.width(8.dp))
                                Text(document.title, modifier = Modifier.weight(1f), textAlign = TextAlign.Start)
                            }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = viewModel::hideDocumentPicker) { Text("取消") } },
    )
}

@Composable
private fun ErrorCard(message: String, onRetry: () -> Unit) {
    Card(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
        colors = CardDefaults.cardColors(containerColor = Color(0xFFFFF2F0)),
    ) {
        Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Default.ErrorOutline, contentDescription = null, tint = Color(0xFFFF4D4F))
            Spacer(Modifier.width(8.dp))
            Text(message, color = Color(0xFFCF1322), modifier = Modifier.weight(1f))
            TextButton(onClick = onRetry) {
                Icon(Icons.Default.Refresh, contentDescription = null)
                Spacer(Modifier.width(4.dp))
                Text("重试")
            }
        }
    }
}

@Composable
private fun BusyOverlay(label: String) {
    Box(
        Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.16f)),
        contentAlignment = Alignment.Center,
    ) {
        Card(colors = CardDefaults.cardColors(containerColor = Color.White)) {
            Column(Modifier.padding(horizontal = 30.dp, vertical = 24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                CircularProgressIndicator(color = PrimaryBlue)
                Spacer(Modifier.height(12.dp))
                Text(label)
            }
        }
    }
}
