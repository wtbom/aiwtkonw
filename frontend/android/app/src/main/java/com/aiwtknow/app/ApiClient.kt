package com.aiwtknow.app

import android.content.ContentResolver
import android.net.Uri
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

class ApiException(message: String, val statusCode: Int? = null) : IOException(message)

class ApiClient(baseUrl: String) {
    private val baseUrl = baseUrl.trimEnd('/')
    private val client = OkHttpClient.Builder()
        .connectTimeout(BuildConfig.REQUEST_TIMEOUT_MS, TimeUnit.MILLISECONDS)
        .readTimeout(BuildConfig.STREAM_TIMEOUT_MS, TimeUnit.MILLISECONDS)
        .writeTimeout(BuildConfig.REQUEST_TIMEOUT_MS, TimeUnit.MILLISECONDS)
        .build()

    private fun endpoint(path: String): String =
        if (path.startsWith("http")) path else "$baseUrl${if (path.startsWith('/')) path else "/$path"}"

    private fun jsonBody(payload: JSONObject): okhttp3.RequestBody =
        payload.toString().toRequestBody("application/json; charset=utf-8".toMediaTypeOrNull())

    private fun errorMessage(response: okhttp3.Response): String {
        val body = response.body?.string().orEmpty()
        return try {
            val json = JSONObject(body)
            json.optString("detail").ifBlank {
                json.optString("message").ifBlank { "请求失败（${response.code}）" }
            }
        } catch (_: Exception) {
            "请求失败（${response.code}）"
        }
    }

    private suspend fun executeJson(request: Request): JSONObject = withContext(Dispatchers.IO) {
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) throw ApiException(errorMessage(response), response.code)
            val text = response.body?.string().orEmpty()
            if (text.isBlank()) JSONObject() else JSONObject(text)
        }
    }

    suspend fun listDocuments(): List<DocumentItem> {
        val request = Request.Builder().url(endpoint("/api/documents")).get().build()
        val json = executeJson(request)
        val items = json.optJSONArray("documents") ?: return emptyList()
        return buildList(items.length()) {
            for (index in 0 until items.length()) {
                val item = items.optJSONObject(index) ?: continue
                add(
                    DocumentItem(
                        docId = item.optString("doc_id"),
                        title = item.optString("title").ifBlank { "未命名文档" },
                        source = item.optString("source"),
                        chunkCount = item.optInt("chunk_count"),
                    ),
                )
            }
        }
    }

    suspend fun deleteDocument(docId: String) {
        val request = Request.Builder().url(endpoint("/api/documents/$docId")).delete().build()
        executeJson(request)
    }

    suspend fun crawl(url: String): String {
        val payload = JSONObject().put("url", url)
        val request = Request.Builder()
            .url(endpoint("/api/crawl"))
            .post(jsonBody(payload))
            .build()
        return executeJson(request).optString("title").ifBlank { "网页" }
    }

    suspend fun uploadDocument(contentResolver: ContentResolver, uri: Uri, title: String) {
        val bytes = withContext(Dispatchers.IO) {
            contentResolver.openInputStream(uri)?.use { it.readBytes() }
                ?: throw ApiException("无法读取所选文件")
        }
        val mime = contentResolver.getType(uri) ?: "application/octet-stream"
        val fileBody = bytes.toRequestBody(mime.toMediaTypeOrNull())
        val multipart = MultipartBody.Builder()
            .setType(MultipartBody.FORM)
            .addFormDataPart("file", title, fileBody)
            .addFormDataPart("title", title)
            .build()
        val request = Request.Builder()
            .url(endpoint("/api/documents/upload"))
            .post(multipart)
            .build()
        executeJson(request)
    }

    suspend fun streamChat(
        path: String,
        payload: JSONObject,
        onDelta: suspend (String) -> Unit,
    ) = withContext(Dispatchers.IO) {
        val request = Request.Builder()
            .url(endpoint(path))
            .post(jsonBody(payload))
            .header("Accept", "text/event-stream")
            .build()

        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) throw ApiException(errorMessage(response), response.code)
            val body = response.body ?: throw ApiException("服务返回为空")
            val reader = body.charStream().buffered()
            while (true) {
                val line = reader.readLine() ?: break
                val data = line.trim().takeIf { it.startsWith("data:") }
                    ?.removePrefix("data:")?.trim().orEmpty()
                if (data.isBlank()) continue
                val event = try {
                    JSONObject(data)
                } catch (_: Exception) {
                    continue
                }
                if (event.optBoolean("done")) break
                val delta = event.optString("delta")
                if (delta.isNotEmpty()) onDelta(delta)
            }
        }
    }
}
