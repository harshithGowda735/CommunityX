package com.sakhie.mother

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build
import android.speech.tts.TextToSpeech
import androidx.core.app.NotificationCompat
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.Locale
import java.util.concurrent.Executors

/**
 * Fires scheduled son-managed reminders even when the Sakhie UI is closed.
 *
 * Delivers an accessible notification with 3 explicit response buttons and
 * optional local TextToSpeech. Never marks a reminder acknowledged merely
 * because it was posted or spoken.
 */
class ReminderAlarmReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val reminderId = intent.getStringExtra("reminder_id") ?: return
        val title = intent.getStringExtra("title") ?: "Your reminder"
        val description = intent.getStringExtra("description").orEmpty()

        val deliveredKey = "delivered_alarm_${reminderId}"
        val dedupePrefs = context.getSharedPreferences("sakhie_reminder_alarms", Context.MODE_PRIVATE)
        if (dedupePrefs.getBoolean(deliveredKey, false)) {
            return
        }
        dedupePrefs.edit().putBoolean(deliveredKey, true).apply()

        postReminderNotification(context, reminderId, title, description)
        reportDeliveryEvent(context, reminderId, "reminder.delivered", "Notification posted by AlarmManager")
        speakLocally(context.applicationContext, "Maa, it is time for your $title reminder.")
    }

    private fun postReminderNotification(
        context: Context,
        reminderId: String,
        title: String,
        description: String,
    ) {
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Scheduled Reminders",
                NotificationManager.IMPORTANCE_HIGH,
            )
            nm.createNotificationChannel(channel)
        }
        val bodyText = if (description.isNotBlank()) "$title — $description" else title

        val openAppIntent = Intent(context, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
            putExtra("activation_source", "reminder_notification")
        }
        val openPending = PendingIntent.getActivity(
            context,
            reminderId.hashCode(),
            openAppIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val donePending = actionPending(context, reminderId, "reminder.acknowledged", 1)
        val repeatPending = actionPending(context, reminderId, "reminder.repeat_requested", 2)
        val unablePending = actionPending(context, reminderId, "reminder.unable_to_complete", 3)

        val notif = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
            .setContentTitle("Reminder from your family")
            .setContentText(bodyText)
            .setStyle(NotificationCompat.BigTextStyle().bigText(bodyText))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .setContentIntent(openPending)
            .addAction(0, "I have done it", donePending)
            .addAction(0, "Remind again", repeatPending)
            .addAction(0, "Couldn't do it", unablePending)
            .build()
        nm.notify(reminderId.hashCode(), notif)
    }

    private fun actionPending(context: Context, reminderId: String, eventType: String, reqOffset: Int): PendingIntent {
        val i = Intent(context, ReminderActionReceiver::class.java).apply {
            action = "com.sakhie.mother.ACTION_REMINDER_RESPONSE"
            putExtra("reminder_id", reminderId)
            putExtra("event_type", eventType)
        }
        return PendingIntent.getBroadcast(
            context,
            reminderId.hashCode() + reqOffset,
            i,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
    }

    private fun reportDeliveryEvent(context: Context, reminderId: String, eventType: String, note: String) {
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
                    .put("note", note)
                    .put("idempotency_key", "alarm:$reminderId:$eventType")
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

    private fun speakLocally(appContext: Context, utterance: String) {
        try {
            var tts: TextToSpeech? = null
            tts = TextToSpeech(appContext) { status ->
                if (status == TextToSpeech.SUCCESS) {
                    tts?.language = Locale("en", "IN")
                    tts?.speak(utterance, TextToSpeech.QUEUE_FLUSH, null, "sakhie_rem_${System.currentTimeMillis()}")
                }
            }
        } catch (_: Exception) {
        }
    }

    companion object {
        const val CHANNEL_ID = "sakhie_scheduled_reminders"
    }
}
