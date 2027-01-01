package com.sakhie.mother

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import androidx.core.app.NotificationCompat
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.Executors

/**
 * Opt-in privacy-first NotificationListenerService for Sakhie scam protection.
 *
 * Strictly does NOT request READ_SMS / RECEIVE_SMS.
 * Never bulk-uploads personal notifications, never opens links/APKs,
 * never deletes or replies to messages, and never auto-activates the microphone.
 *
 * On-device filtering & redaction run BEFORE anything leaves the phone.
 */
class SakhieNotificationListener : NotificationListenerService() {
    private val executor = Executors.newSingleThreadExecutor()
    private val http = OkHttpClient()

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        val posted = sbn ?: return
        val pkg = posted.packageName ?: return
        if (pkg == packageName || pkg !in MONITORED_PACKAGES) return

        val extras = posted.notification.extras ?: return
        val title = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty()
        val text = extras.getCharSequence(Notification.EXTRA_BIG_TEXT)?.toString()
            ?: extras.getCharSequence(Notification.EXTRA_TEXT)?.toString().orEmpty()
        if (text.isBlank() && title.isBlank()) return

        // On-device pre-filter: ignore benign notifications completely
        val combined = "$title $text".trim()
        if (!hasSuspiciousSignal(combined)) return

        // Deduplicate repeated/updated identical notifications within 5 minutes
        if (isDuplicate("$pkg|$title|$text")) return

        // On-device privacy redaction BEFORE transmission
        val redacted = redactSensitive(combined)
        val attachmentName = apkRegex.find(combined)?.value

        val prefs = getSharedPreferences("sakhie_pairing", Context.MODE_PRIVATE)
        val motherId = prefs.getString("mother_id", null) ?: return
        val token = prefs.getString("mother_token", null) ?: return
        val apiBase = prefs.getString("api_base_url", null)
            ?.takeIf { it.isNotBlank() }
            ?.trimEnd('/')
            ?: BuildConfig.SAKHIE_API_BASE_URL.trimEnd('/')

        executor.execute {
            try {
                val payload = JSONObject()
                    .put("mother_id", motherId)
                    .put("text", redacted)
                    .put("sender", title.take(80))
                    .put("source_app", pkg)
                    .put("use_llm_enrichment", true)
                if (attachmentName != null) {
                    payload.put("attachment_name", attachmentName)
                }
                val req = Request.Builder()
                    .url("$apiBase/api/v1/safety/analyze")
                    .header("Authorization", "Bearer $token")
                    .post(payload.toString().toRequestBody("application/json".toMediaType()))
                    .build()
                http.newCall(req).execute().use { res ->
                    if (!res.isSuccessful) return@use
                    val body = JSONObject(res.body?.string().orEmpty())
                    val analysis = body.optJSONObject("analysis") ?: return@use
                    val risk = analysis.optString("risk_level", "low")
                    if (risk == "medium" || risk == "high" || risk == "critical") {
                        val urgent = analysis.optString("urgent_warning")
                            .ifBlank { "This message looks suspicious. Please do not open links or download files." }
                        showWarningNotification(risk, urgent)
                    }
                }
            } catch (_: Exception) {
                // Stay quiet offline; never block or crash the device
            }
        }
    }

    private fun showWarningNotification(risk: String, message: String) {
        try {
            val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val channel = NotificationChannel(
                    SAFETY_CHANNEL_ID,
                    "Safety Warnings",
                    NotificationManager.IMPORTANCE_HIGH,
                )
                nm.createNotificationChannel(channel)
            }
            val openIntent = Intent(this, MainActivity::class.java).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                putExtra("activation_source", "safety_notification")
            }
            val pending = PendingIntent.getActivity(
                this,
                SAFETY_NOTIF_ID,
                openIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            val notification = NotificationCompat.Builder(this, SAFETY_CHANNEL_ID)
                .setSmallIcon(android.R.drawable.ic_dialog_alert)
                .setContentTitle("Sakhie safety check ($risk risk)")
                .setContentText("Maa, $message Tap Sakhie if you want me to explain.")
                .setStyle(NotificationCompat.BigTextStyle().bigText("Maa, $message Tap Sakhie if you want me to explain."))
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setAutoCancel(true)
                .setContentIntent(pending)
                .build()
            nm.notify(SAFETY_NOTIF_ID, notification)
        } catch (_: Exception) {
        }
    }

    override fun onDestroy() {
        executor.shutdownNow()
        super.onDestroy()
    }

    companion object {
        private const val SAFETY_CHANNEL_ID = "sakhie_safety_warnings"
        private const val SAFETY_NOTIF_ID = 4601
        private const val DEDUPE_WINDOW_MS = 5 * 60 * 1000L
        private val seenNotifications = LinkedHashMap<Int, Long>()

        @Synchronized
        fun isDuplicate(signature: String): Boolean {
            val now = System.currentTimeMillis()
            val iter = seenNotifications.entries.iterator()
            while (iter.hasNext()) {
                if (now - iter.next().value > DEDUPE_WINDOW_MS) iter.remove()
            }
            val key = signature.hashCode()
            if (seenNotifications.containsKey(key)) return true
            seenNotifications[key] = now
            if (seenNotifications.size > 100) {
                val oldest = seenNotifications.entries.iterator()
                if (oldest.hasNext()) {
                    oldest.next()
                    oldest.remove()
                }
            }
            return false
        }

        val MONITORED_PACKAGES = setOf(
            "com.whatsapp",
            "com.google.android.apps.messaging",
            "com.android.mms",
            "com.samsung.android.messaging",
            "com.vivo.message",
            "com.google.android.gm",
            "com.phonepe.app",
            "com.google.android.apps.nbu.paisa.user",
        )

        private val apkRegex = Regex("""\b[\w\-.]+\.apk\b""", RegexOption.IGNORE_CASE)
        private val urlRegex = Regex("""https?://[^\s<>"']+""", RegexOption.IGNORE_CASE)
        private val longDigits = Regex("""\b\d{9,16}\b""")
        private val otpDigits = Regex("""\b\d{4,8}\b""")

        private val suspiciousTerms = listOf(
            ".apk", "kyc", "account blocked", "account will be blocked", "suspended",
            "otp", "upi pin", "lottery", "you won", "prize", "refund", "cashback",
            "urgent", "immediately", "customer care", "helpline", "unknown sources",
            "install this app", "bit.ly", "tinyurl", "shorturl",
        )

        fun hasSuspiciousSignal(text: String): Boolean {
            val low = text.lowercase()
            return urlRegex.containsMatchIn(low) || suspiciousTerms.any { it in low }
        }

        fun redactSensitive(text: String): String {
            return text
                .replace(longDigits, "[REDACTED_NUMBER]")
                .replace(otpDigits, "[REDACTED_CODE]")
                .trim()
                .take(1000)
        }
    }
}
