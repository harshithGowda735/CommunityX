package com.sakhie.mother

import android.app.NotificationManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.Executors

/**
 * Handles explicit mother responses from scheduled reminder notifications
 * without opening the app or auto-starting the microphone.
 */
class ReminderActionReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val reminderId = intent.getStringExtra("reminder_id") ?: return
        val eventType = intent.getStringExtra("event_type") ?: return

        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        nm.cancel(reminderId.hashCode())

        val prefs = context.getSharedPreferences("sakhie_pairing", Context.MODE_PRIVATE)
        val token = prefs.getString("mother_token", null) ?: return
        val apiBase = prefs.getString("api_base_url", null)
            ?.takeIf { it.isNotBlank() }
            ?.trimEnd('/')
            ?: BuildConfig.SAKHIE_API_BASE_URL.trimEnd('/')

        val exec = Executors.newSingleThreadExecutor()
        exec.execute {
            try {
                val payload = JSONObject()
                    .put("event_type", eventType)
                    .put("note", "Responded from reminder notification button")
                    .put("idempotency_key", "notif_btn:$reminderId:$eventType:${System.currentTimeMillis() / 10000}")
                    .toString()
                    .toRequestBody("application/json".toMediaType())
                val req = Request.Builder()
                    .url("$apiBase/api/v1/reminders/$reminderId/events")
                    .header("Authorization", "Bearer $token")
                    .post(payload)
                    .build()
                OkHttpClient().newCall(req).execute().close()
            } catch (_: Exception) {
            } finally {
                exec.shutdown()
            }
        }
    }
}
