package com.sakhie.mother.actions

import android.content.Context
import android.content.Intent
import android.net.Uri
import com.sakhie.mother.FloatingBubbleService
import com.sakhie.mother.MainActivity
import com.sakhie.mother.PlaybackExecutor
import com.sakhie.mother.SakhieAccessibilityService

/**
 * Centralized Android Action Gateway.
 * Validates action types, parameters, and required permissions before executing
 * any device operation. Never executes arbitrary packages or shell commands.
 */
object AndroidActionGateway {
    suspend fun execute(
        context: Context,
        action: AndroidAction,
        currentMediaLabel: String = "",
    ): ActionResult {
        return when (action.type) {
            "music.play" -> {
                val query = action.parameters.optString("query").trim()
                if (query.isBlank()) {
                    ActionResult("failed", action.type, "Missing music search query")
                } else {
                    val preId = action.parameters.optString("video_id").takeIf { it.isNotBlank() }
                    val state = PlaybackExecutor.playQuery(context, query, preId)
                    ActionResult(state.status, action.type, state.detail, state.label)
                }
            }

            "music.pause", "media.pause" -> MediaAction.pause(context, currentMediaLabel)
            "music.stop", "media.stop" -> MediaAction.stop(context, currentMediaLabel)
            "media.play", "music.resume" -> MediaAction.play(context)
            "media.next" -> MediaAction.next(context)
            "media.previous" -> MediaAction.previous(context)

            "media.volume_set" -> {
                val hasLevel = action.parameters.has("level") && !action.parameters.isNull("level")
                val level = if (hasLevel) action.parameters.optInt("level", 50) else null
                val direction = action.parameters.optString("direction").takeIf { it.isNotBlank() }
                MediaAction.adjustVolume(context, levelPercent = level, direction = direction)
            }

            "app.open" -> {
                val pkg = action.parameters.optString("package_name")
                    .ifBlank { action.parameters.optString("app") }
                if (pkg.isBlank()) {
                    ActionResult("failed", action.type, "Missing application name")
                } else {
                    val res = AppLaunchAction.open(context, pkg)
                    if (res.status == "completed") {
                        FloatingBubbleService.show(context)
                    }
                    res
                }
            }

            "app.return_to_sakhie" -> {
                try {
                    FloatingBubbleService.hide(context)
                    context.getSharedPreferences("sakhie_pairing", Context.MODE_PRIVATE)
                        .edit()
                        .putBoolean("travel_handoff_pending", false)
                        .apply()
                    val returnIntent = Intent(context, MainActivity::class.java).apply {
                        addFlags(
                            Intent.FLAG_ACTIVITY_NEW_TASK or
                                Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or
                                Intent.FLAG_ACTIVITY_SINGLE_TOP
                        )
                    }
                    context.startActivity(returnIntent)
                    ActionResult("completed", action.type, "Returned to Sakhie", "Sakhie")
                } catch (e: Exception) {
                    ActionResult("failed", action.type, e.message ?: "Could not return to Sakhie")
                }
            }

            "android.navigation_back" -> {
                val service = SakhieAccessibilityService.instance
                    ?: return ActionResult(
                        "permission_required",
                        action.type,
                        "Please enable Sakhie Accessibility in Android Settings to navigate back.",
                    )
                if (service.goBack()) {
                    ActionResult("completed", action.type, "Navigated back")
                } else {
                    ActionResult("failed", action.type, "Could not navigate back on this screen")
                }
            }

            "android.scroll" -> {
                val fgPkg = SakhieAccessibilityService.currentForegroundPackage?.lowercase().orEmpty()
                if (fgPkg in SakhieAccessibilityService.FINANCIAL_BLOCKED_PACKAGES) {
                    return ActionResult(
                        "unsupported",
                        action.type,
                        "Automated scrolling inside payment apps is disabled for your safety.",
                    )
                }
                val service = SakhieAccessibilityService.instance
                    ?: return ActionResult(
                        "permission_required",
                        action.type,
                        "Please enable Sakhie Accessibility in Android Settings to scroll.",
                    )
                val direction = action.parameters.optString("direction", "down").lowercase()
                if (service.scroll(direction)) {
                    ActionResult("completed", action.type, "Scrolled $direction")
                } else {
                    ActionResult("failed", action.type, "No scrollable view found")
                }
            }

            "accessibility.click" -> {
                val fgPkg = SakhieAccessibilityService.currentForegroundPackage?.lowercase().orEmpty()
                if (fgPkg in SakhieAccessibilityService.FINANCIAL_BLOCKED_PACKAGES) {
                    return ActionResult(
                        "unsupported",
                        action.type,
                        "Automated tapping inside payment apps is disabled for your safety.",
                    )
                }
                val service = SakhieAccessibilityService.instance
                    ?: return ActionResult(
                        "permission_required",
                        action.type,
                        "Please enable Sakhie Accessibility in Android Settings to tap controls.",
                    )
                val target = action.parameters.optString("target_description").trim()
                if (target.isBlank()) {
                    ActionResult("failed", action.type, "Missing target control description")
                } else if (service.clickByDescription(target)) {
                    ActionResult("completed", action.type, "Tapped '$target'")
                } else {
                    ActionResult("failed", action.type, "Could not find '$target' on the current screen")
                }
            }

            "travel.open_uber" -> {
                val url = action.parameters.optString("uber_deep_link").trim()
                val travelId = action.parameters.optString("travel_id").trim()
                if (!url.startsWith("https://m.uber.com/")) {
                    ActionResult("failed", action.type, "Invalid Uber handoff link")
                } else {
                    try {
                        // Persist pending travel handoff so MainActivity detects return without auto-starting mic
                        val prefs = context.getSharedPreferences("sakhie_pairing", Context.MODE_PRIVATE)
                        prefs.edit()
                            .putBoolean("travel_handoff_pending", true)
                            .putString("pending_travel_id", travelId)
                            .apply()

                        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        context.startActivity(intent)
                        FloatingBubbleService.show(context)
                        ActionResult("completed", action.type, "Opened Uber for review", "Uber Auto")
                    } catch (_: android.content.ActivityNotFoundException) {
                        // Safe browser fallback when Uber app is not installed
                        try {
                            val webIntent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
                                addCategory(Intent.CATEGORY_BROWSABLE)
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                            context.startActivity(webIntent)
                            FloatingBubbleService.show(context)
                            ActionResult("completed", action.type, "Opened Uber link in browser", "Uber Web")
                        } catch (e: Exception) {
                            ActionResult("failed", action.type, e.message ?: "Uber app and browser handoff unavailable")
                        }
                    } catch (e: Exception) {
                        ActionResult("failed", action.type, e.message ?: "Uber app is not available")
                    }
                }
            }

            else -> ActionResult("unsupported", action.type, "Action '${action.type}' is not supported")
        }
    }
}
