package com.aiwtknow.app

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.first
import org.json.JSONArray
import org.json.JSONObject

private val Context.appDataStore by preferencesDataStore(name = "ai_knowledge_base")

class LocalStore(private val context: Context) {
    private val sessionKey = stringPreferencesKey("session_id")
    private val docKey = stringPreferencesKey("doc_id")
    private val messagesKey = stringPreferencesKey("chat_messages")

    suspend fun readSessionId(): String = context.appDataStore.data.first()[sessionKey].orEmpty()

    suspend fun readDocId(): String = context.appDataStore.data.first()[docKey].orEmpty()

    suspend fun readMessages(): List<ChatMessage> {
        val raw = context.appDataStore.data.first()[messagesKey].orEmpty()
        if (raw.isBlank()) return emptyList()
        return try {
            val array = JSONArray(raw)
            buildList(array.length()) {
                for (i in 0 until array.length()) {
                    val item = array.optJSONObject(i) ?: continue
                    add(ChatMessage(item.optString("role"), item.optString("content")))
                }
            }
        } catch (_: Exception) {
            emptyList()
        }
    }

    suspend fun saveSession(sessionId: String, docId: String) {
        context.appDataStore.edit {
            it[sessionKey] = sessionId
            if (docId.isBlank()) it.remove(docKey) else it[docKey] = docId
        }
    }

    suspend fun saveMessages(messages: List<ChatMessage>) {
        val array = JSONArray()
        messages.forEach { array.put(JSONObject().put("role", it.role).put("content", it.content)) }
        context.appDataStore.edit { it[messagesKey] = array.toString() }
    }

    suspend fun clearConversation() {
        context.appDataStore.edit {
            it.remove(sessionKey)
            it.remove(docKey)
            it.remove(messagesKey)
        }
    }
}
