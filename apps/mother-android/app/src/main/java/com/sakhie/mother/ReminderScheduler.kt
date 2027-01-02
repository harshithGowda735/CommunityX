package com.sakhie.mother

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant

/**
 * Reliable local reminder scheduler using Android AlarmManager.
 *
 * - Schedules son-created reminders locally so they trigger even when Sakhie UI is closed.
 * - Uses setExactAndAllowWhileIdle when exact-alarm permission is granted,
 *   and gracefully falls back to setAndAllowWhileIdle otherwise.
 * - Fires slightly overdue (undelivered) reminders promptly instead of dropping them.
 * - Persists scheduled reminder metadata for reboot/timezone reconciliation.
 * - Cancels paused/cancelled/superseded reminders to prevent duplicate delivery.
 */
object ReminderScheduler {
    private const val PREFS_NAME = "sakhie_reminder_alarms"
    private const val KEY_SCHEDULES = "scheduled_json"

    fun syncFromBackendArray(context: Context, arr: JSONArray) {
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val oldArr = try {
            JSONArray(prefs.getString(KEY_SCHEDULES, "[]") ?: "[]")
        } catch (_: Exception) {
            JSONArray()
        }

        val activeIds = mutableSetOf<String>()
        val nextArr = JSONArray()
        val nowMs = System.currentTimeMillis()

        for (i in 0 until arr.length()) {
            val obj = arr.getJSONObject(i)
            val id = obj.optString("id")
            val status = obj.optString("status")
            val title = obj.optString("title", "Your reminder")
            val description = obj.optString("description", "")
            val scheduledAt = obj.optString("scheduled_at", "")
            val category = obj.optString("category", "custom")
            val medicineName = obj.optString("medicine_name", "")
            val mealTiming = obj.optString("meal_timing", "")
            val rxConfirmed = obj.optBoolean("prescription_confirmed", false)
            val tabletQty = obj.optString("tablet_quantity", "")
            val dosage = obj.optString("prescribed_dosage", "")

            if (id.isBlank() || status in listOf("cancelled", "paused", "acknowledged")) continue

            val triggerMs = parseIsoToMillis(scheduledAt) ?: continue
            // Skip very stale reminders (> 6 hours in the past)
            if (triggerMs < nowMs - 6 * 60 * 60 * 1000L) continue
            // If already delivered via alarm, don't re-fire duplicate
            if (triggerMs <= nowMs && prefs.getBoolean("delivered_alarm_$id", false)) continue
            // If overdue within grace window and not yet delivered, fire 2 seconds from now
            val effectiveTrigger = if (triggerMs <= nowMs) nowMs + 2_000L else triggerMs

            activeIds.add(id)
            scheduleAlarm(
                context = context,
                reminderId = id,
                title = title,
                description = description,
                triggerAtMillis = effectiveTrigger,
                category = category,
                medicineName = medicineName,
                mealTiming = mealTiming,
                rxConfirmed = rxConfirmed,
                tabletQty = tabletQty,
                dosage = dosage,
            )
            nextArr.put(
                JSONObject()
                    .put("id", id)
                    .put("title", title)
                    .put("description", description)
                    .put("category", category)
                    .put("medicine_name", medicineName)
                    .put("meal_timing", mealTiming)
                    .put("prescription_confirmed", rxConfirmed)
                    .put("tablet_quantity", tabletQty)
                    .put("prescribed_dosage", dosage)
                    .put("trigger_ms", effectiveTrigger)
            )
        }

        // Cancel any previously scheduled alarm no longer active
        for (i in 0 until oldArr.length()) {
            val oldId = oldArr.optJSONObject(i)?.optString("id").orEmpty()
            if (oldId.isNotBlank() && oldId !in activeIds) {
                cancelAlarm(context, oldId)
            }
        }

        prefs.edit().putString(KEY_SCHEDULES, nextArr.toString()).apply()
    }

    fun reschedulePersisted(context: Context) {
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val arr = try {
            JSONArray(prefs.getString(KEY_SCHEDULES, "[]") ?: "[]")
        } catch (_: Exception) {
            return
        }
        val nowMs = System.currentTimeMillis()
        for (i in 0 until arr.length()) {
            val obj = arr.optJSONObject(i) ?: continue
            val id = obj.optString("id")
            val triggerMs = obj.optLong("trigger_ms", 0L)
            if (id.isNotBlank() && triggerMs > nowMs) {
                scheduleAlarm(
                    context = context,
                    reminderId = id,
                    title = obj.optString("title", "Your reminder"),
                    description = obj.optString("description", ""),
                    triggerAtMillis = triggerMs,
                    category = obj.optString("category", "custom"),
                    medicineName = obj.optString("medicine_name", ""),
                    mealTiming = obj.optString("meal_timing", ""),
                    rxConfirmed = obj.optBoolean("prescription_confirmed", false),
                    tabletQty = obj.optString("tablet_quantity", ""),
                    dosage = obj.optString("prescribed_dosage", ""),
                )
            }
        }
    }

    fun scheduleAlarm(
        context: Context,
        reminderId: String,
        title: String,
        description: String,
        triggerAtMillis: Long,
        category: String = "custom",
        medicineName: String = "",
        mealTiming: String = "",
        rxConfirmed: Boolean = false,
        tabletQty: String = "",
        dosage: String = "",
    ) {
        val am = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
        val pending = buildAlarmPendingIntent(
            context,
            reminderId,
            title,
            description,
            category,
            medicineName,
            mealTiming,
            rxConfirmed,
            tabletQty,
            dosage,
        )
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !am.canScheduleExactAlarms()) {
                am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAtMillis, pending)
            } else {
                am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAtMillis, pending)
            }
        } catch (_: SecurityException) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAtMillis, pending)
        }
    }

    fun cancelAlarm(context: Context, reminderId: String) {
        val am = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
        val pending = buildAlarmPendingIntent(context, reminderId, "", "", "custom", "", "", false, "", "")
        am.cancel(pending)
    }

    private fun buildAlarmPendingIntent(
        context: Context,
        reminderId: String,
        title: String,
        description: String,
        category: String,
        medicineName: String,
        mealTiming: String,
        rxConfirmed: Boolean,
        tabletQty: String,
        dosage: String,
    ): PendingIntent {
        val intent = Intent(context, ReminderAlarmReceiver::class.java).apply {
            action = "com.sakhie.mother.ACTION_FIRE_REMINDER"
            putExtra("reminder_id", reminderId)
            putExtra("title", title)
            putExtra("description", description)
            putExtra("category", category)
            putExtra("medicine_name", medicineName)
            putExtra("meal_timing", mealTiming)
            putExtra("prescription_confirmed", rxConfirmed)
            putExtra("tablet_quantity", tabletQty)
            putExtra("prescribed_dosage", dosage)
        }
        return PendingIntent.getBroadcast(
            context,
            reminderId.hashCode(),
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
    }

    private fun parseIsoToMillis(raw: String): Long? {
        if (raw.isBlank()) return null
        return try {
            Instant.parse(raw).toEpochMilli()
        } catch (_: Exception) {
            null
        }
    }
}
