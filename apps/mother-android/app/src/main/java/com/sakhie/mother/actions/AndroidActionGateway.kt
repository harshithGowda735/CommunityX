package com.sakhie.mother.actions

import android.content.Context
import android.content.Intent
import android.net.Uri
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
                    AppLaunchAction.open(context, pkg)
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
                if (!url.startsWith("https://m.uber.com/")) {
                    ActionResult("failed", action.type, "Invalid Uber handoff link")
                } else {
                    try {
                        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        context.startActivity(intent)
                        ActionResult("completed", action.type, "Opened Uber booking screen for review", "Uber Auto")
                    } catch (e: Exception) {
                        ActionResult("failed", action.type, e.message ?: "Uber app is not available")
                    }
                }
            }

            else -> ActionResult("unsupported", action.type, "Action '${action.type}' is not supported")
        }
    }
}
