package com.sakhie.mother

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * Reconciles persisted local reminder alarms after device reboot or timezone change.
 */
class ReminderBootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        when (intent.action) {
            Intent.ACTION_BOOT_COMPLETED,
            Intent.ACTION_TIMEZONE_CHANGED,
            Intent.ACTION_TIME_CHANGED -> {
                ReminderScheduler.reschedulePersisted(context)
            }
        }
    }
}
