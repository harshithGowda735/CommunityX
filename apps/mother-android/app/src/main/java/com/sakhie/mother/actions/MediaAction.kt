package com.sakhie.mother.actions

import android.content.Context
import android.media.AudioManager
import android.view.KeyEvent
import com.sakhie.mother.PlaybackExecutor

/**
 * System-wide media controls using Android AudioManager APIs and PlaybackExecutor.
 * Reports honest status if a device operation fails or is unsupported.
 */
object MediaAction {
    fun play(context: Context): ActionResult =
        dispatchMediaKey(context, KeyEvent.KEYCODE_MEDIA_PLAY, "playing", "media.play", "Resumed playback")

    fun pause(context: Context, label: String): ActionResult {
        val state = PlaybackExecutor.pause(context, label)
        return ActionResult(state.status, "media.pause", state.detail, state.label)
    }

    fun stop(context: Context, label: String): ActionResult {
        val state = PlaybackExecutor.stop(context, label)
        return ActionResult(state.status, "media.stop", state.detail, state.label)
    }

    fun next(context: Context): ActionResult =
        dispatchMediaKey(context, KeyEvent.KEYCODE_MEDIA_NEXT, "completed", "media.next", "Skipped to next track")

    fun previous(context: Context): ActionResult =
        dispatchMediaKey(context, KeyEvent.KEYCODE_MEDIA_PREVIOUS, "completed", "media.previous", "Returned to previous track")

    fun adjustVolume(context: Context, levelPercent: Int? = null, direction: String? = null): ActionResult {
        return try {
            val audio = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
            val maxVol = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
            when {
                levelPercent != null -> {
                    val clamped = levelPercent.coerceIn(0, 100)
                    val target = (maxVol * clamped / 100.0).toInt().coerceIn(0, maxVol)
                    audio.setStreamVolume(AudioManager.STREAM_MUSIC, target, AudioManager.FLAG_SHOW_UI)
                    ActionResult("completed", "media.volume_set", "Volume set to $clamped%", "Volume $clamped%")
                }
                direction == "up" -> {
                    audio.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_RAISE, AudioManager.FLAG_SHOW_UI)
                    ActionResult("completed", "media.volume_set", "Increased volume", "Volume up")
                }
                direction == "down" -> {
                    audio.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_LOWER, AudioManager.FLAG_SHOW_UI)
                    ActionResult("completed", "media.volume_set", "Decreased volume", "Volume down")
                }
                else -> ActionResult("failed", "media.volume_set", "Missing volume level or direction")
            }
        } catch (e: Exception) {
            ActionResult("failed", "media.volume_set", e.message ?: "Could not change volume")
        }
    }

    private fun dispatchMediaKey(
        context: Context,
        keyCode: Int,
        status: String,
        action: String,
        message: String,
    ): ActionResult {
        return try {
            val audio = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
            audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, keyCode))
            audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, keyCode))
            ActionResult(status, action, message)
        } catch (e: Exception) {
            ActionResult("failed", action, e.message ?: "Media control failed")
        }
    }
}
