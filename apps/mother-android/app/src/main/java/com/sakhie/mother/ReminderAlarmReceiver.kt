package com.sakhie.mother

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.util.Log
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
 * - Delivers an accessible notification with explicit response buttons.
 * - Speaks the reminder aloud in Maa's selected language (kn-IN / hi-IN / en-IN)
 *   using goAsync() + a strong TTS reference so Android never kills TTS early.
 * - Only mentions meal timing or dosage when explicitly configured/confirmed.
 * - Never marks a reminder acknowledged or medicine taken merely because it fired.
 */
class ReminderAlarmReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val reminderId = intent.getStringExtra("reminder_id") ?: return
        val title = intent.getStringExtra("title") ?: "Your reminder"
        val description = intent.getStringExtra("description").orEmpty()
        val category = intent.getStringExtra("category") ?: "custom"
        val medicineName = intent.getStringExtra("medicine_name").orEmpty()
        val mealTiming = intent.getStringExtra("meal_timing").orEmpty()
        val rxConfirmed = intent.getBooleanExtra("prescription_confirmed", false)
        val tabletQty = intent.getStringExtra("tablet_quantity").orEmpty()
        val dosage = intent.getStringExtra("prescribed_dosage").orEmpty()

        val deliveredKey = "delivered_alarm_${reminderId}"
        val dedupePrefs = context.getSharedPreferences("sakhie_reminder_alarms", Context.MODE_PRIVATE)
        if (dedupePrefs.getBoolean(deliveredKey, false)) {
            return
        }
        dedupePrefs.edit().putBoolean(deliveredKey, true).apply()

        val pairingPrefs = context.getSharedPreferences("sakhie_pairing", Context.MODE_PRIVATE)
        val prefLang = pairingPrefs.getString("preferred_language", "en-IN") ?: "en-IN"

        val spokenText = buildSpokenReminder(
            lang = prefLang,
            title = title,
            description = description,
            category = category,
            medicineName = medicineName,
            mealTiming = mealTiming,
            rxConfirmed = rxConfirmed,
            tabletQty = tabletQty,
            dosage = dosage,
        )

        postReminderNotification(context, reminderId, title, if (description.isNotBlank()) description else spokenText)
        reportDeliveryEvent(context, reminderId, "reminder.delivered", "Notification posted by AlarmManager")

        val pendingResult = goAsync()
        speakLocally(context.applicationContext, spokenText, prefLang, pendingResult)
    }

    private fun buildSpokenReminder(
        lang: String,
        title: String,
        description: String,
        category: String,
        medicineName: String,
        mealTiming: String,
        rxConfirmed: Boolean,
        tabletQty: String,
        dosage: String,
    ): String {
        val isMed = category == "medication"
        val label = if (isMed && medicineName.isNotBlank()) medicineName else title
        if (isMed) {
            val mealLine = when (lang) {
                "kn-IN" -> when (mealTiming) {
                    "before_food" -> " ನಿಮ್ಮ ಜ್ಞಾಪನೆಯ ಪ್ರಕಾರ ಊಟಕ್ಕೆ ಮೊದಲು ತೆಗೆದುಕೊಳ್ಳಬೇಕು."
                    "after_food" -> " ನಿಮ್ಮ ಜ್ಞಾಪನೆಯ ಪ್ರಕಾರ ಊಟದ ನಂತರ ತೆಗೆದುಕೊಳ್ಳಬೇಕು."
                    "with_food" -> " ನಿಮ್ಮ ಜ್ಞಾಪನೆಯ ಪ್ರಕಾರ ಊಟದ ಜೊತೆ ತೆಗೆದುಕೊಳ್ಳಬೇಕು."
                    else -> ""
                }
                "hi-IN" -> when (mealTiming) {
                    "before_food" -> " आपकी जानकारी के अनुसार इसे खाना खाने से पहले लेना है।"
                    "after_food" -> " आपकी जानकारी के अनुसार इसे खाना खाने के बाद लेना है।"
                    "with_food" -> " आपकी जानकारी के अनुसार इसे खाना खाने के साथ लेना है।"
                    else -> ""
                }
                else -> when (mealTiming) {
                    "before_food" -> " Your reminder says to take it before food."
                    "after_food" -> " Your reminder says to take it after food."
                    "with_food" -> " Your reminder says to take it with food."
                    else -> ""
                }
            }
            val rxBits = if (rxConfirmed) listOf(tabletQty, dosage).filter { it.isNotBlank() }.joinToString(" ") else ""
            val rxTail = if (rxBits.isNotBlank()) " $rxBits." else ""
            return when (lang) {
                "kn-IN" -> "ಅಮ್ಮ, ನಿಮ್ಮ ಔಷಧಿಯ ಸಮಯವಾಗಿದೆ: $label.$mealLine$rxTail"
                "hi-IN" -> "माँ, आपकी दवाई का समय हो गया है: $label.$mealLine$rxTail"
                else -> "Maa, it's time for your medicine: $label.$mealLine$rxTail"
            }
        }
        val extra = if (description.isNotBlank()) " $description" else ""
        return when (lang) {
            "kn-IN" -> "ಅಮ್ಮ, ನಿಮಗೊಂದು ನೆನಪಿಸುವಿಕೆ ಇದೆ: $label.$extra"
            "hi-IN" -> "माँ, आपके लिए एक याद दिलाना है: $label.$extra"
            else -> "Maa, it is time for your $label reminder.$extra"
        }
    }

    private fun postReminderNotification(
        context: Context,
        reminderId: String,
        title: String,
        body: String,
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
        val bodyText = if (body.isNotBlank()) "$title — $body" else title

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

    private fun speakLocally(
        appContext: Context,
        utterance: String,
        prefLang: String,
        pendingResult: PendingResult,
    ) {
        var finished = false
        val mainHandler = Handler(Looper.getMainLooper())
        fun complete() {
            if (finished) return
            finished = true
            try {
                activeTts?.stop()
                activeTts?.shutdown()
            } catch (_: Exception) {
            }
            activeTts = null
            try {
                pendingResult.finish()
            } catch (_: Exception) {
            }
        }

        // Safety cap so broadcast receiver always finishes cleanly
        mainHandler.postDelayed({ complete() }, 9_000L)

        try {
            val locale = when (prefLang) {
                "kn-IN" -> Locale.forLanguageTag("kn-IN")
                "hi-IN" -> Locale.forLanguageTag("hi-IN")
                else -> Locale.forLanguageTag("en-IN")
            }
            activeTts = TextToSpeech(appContext) { status ->
                Log.i("SakhieTTS", "init status=$status lang=$prefLang")
                if (status != TextToSpeech.SUCCESS) {
                    complete()
                    return@TextToSpeech
                }
                val tts = activeTts ?: run {
                    complete()
                    return@TextToSpeech
                }
                tts.setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ALARM)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                val res = tts.setLanguage(locale)
                Log.i("SakhieTTS", "setLanguage($locale)=$res")
                if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
                    val fallbackRes = tts.setLanguage(Locale.forLanguageTag("en-IN"))
                    Log.i("SakhieTTS", "fallback setLanguage(en-IN)=$fallbackRes")
                }
                tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(utteranceId: String?) {
                        Log.i("SakhieTTS", "onStart $utteranceId")
                    }
                    override fun onDone(utteranceId: String?) {
                        Log.i("SakhieTTS", "onDone $utteranceId")
                        mainHandler.post { complete() }
                    }
                    @Deprecated("Deprecated in Java")
                    override fun onError(utteranceId: String?) {
                        Log.e("SakhieTTS", "onError $utteranceId")
                        mainHandler.post { complete() }
                    }
                })
                val speakCode = tts.speak(utterance, TextToSpeech.QUEUE_FLUSH, null, "sakhie_rem_${System.currentTimeMillis()}")
                Log.i("SakhieTTS", "speakCode=$speakCode")
            }
        } catch (_: Exception) {
            complete()
        }
    }

    companion object {
        const val CHANNEL_ID = "sakhie_scheduled_reminders"
        @Volatile
        private var activeTts: TextToSpeech? = null
    }
}
