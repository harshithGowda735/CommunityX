package com.sakhie.mother.actions

import android.content.Context
import android.content.Intent
import android.provider.MediaStore
import android.provider.Settings

/**
 * Launches only explicitly allowlisted apps using supported Android intents.
 * Never executes arbitrary packages or shell commands.
 */
object AppLaunchAction {
    val ALLOWED_PACKAGES = mapOf(
        "com.google.android.youtube" to "YouTube",
        "com.whatsapp" to "WhatsApp",
        "com.spotify.music" to "Spotify",
        "com.google.android.apps.youtube.music" to "YouTube Music",
        "com.android.settings" to "Settings",
        "com.google.android.deskclock" to "Clock",
        "com.phonepe.app" to "PhonePe",
        "com.google.android.apps.nbu.paisa.user" to "Google Pay",
    )

    fun open(context: Context, packageOrAlias: String): ActionResult {
        val target = packageOrAlias.trim().lowercase()
        return try {
            when (target) {
                "camera", "com.android.camera", "com.android.camera2" -> {
                    val intent = Intent(MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    context.startActivity(intent)
                    ActionResult("completed", "app.open", "Opened Camera", "Camera")
                }

                "settings", "com.android.settings" -> {
                    val intent = Intent(Settings.ACTION_SETTINGS).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    context.startActivity(intent)
                    ActionResult("completed", "app.open", "Opened Settings", "Settings")
                }

                else -> {
                    val resolvedPkg = resolveAllowlistedPackage(target)
                        ?: return ActionResult(
                            "unsupported",
                            "app.open",
                            "That app is not in the supported safe app list.",
                            packageOrAlias,
                        )
                    val launchIntent = context.packageManager.getLaunchIntentForPackage(resolvedPkg)
                        ?: return ActionResult(
                            "failed",
                            "app.open",
                            "${ALLOWED_PACKAGES[resolvedPkg] ?: resolvedPkg} is not installed on this phone.",
                            resolvedPkg,
                        )
                    launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    context.startActivity(launchIntent)
                    val label = ALLOWED_PACKAGES[resolvedPkg] ?: resolvedPkg
                    ActionResult("completed", "app.open", "$label opened successfully", label)
                }
            }
        } catch (e: Exception) {
            ActionResult(
                "failed",
                "app.open",
                e.message ?: "Unable to open application",
                packageOrAlias,
            )
        }
    }

    private fun resolveAllowlistedPackage(raw: String): String? {
        if (raw in ALLOWED_PACKAGES) return raw
        return when (raw) {
            "youtube", "yt" -> "com.google.android.youtube"
            "whatsapp", "wa" -> "com.whatsapp"
            "spotify" -> "com.spotify.music"
            "youtube music", "yt music" -> "com.google.android.apps.youtube.music"
            "clock", "alarm" -> "com.google.android.deskclock"
            "phonepe", "phone pe" -> "com.phonepe.app"
            "google pay", "gpay", "g pay" -> "com.google.android.apps.nbu.paisa.user"
            else -> null
        }
    }
}
