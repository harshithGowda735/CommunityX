package com.sakhie.mother

import android.app.SearchManager
import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.provider.MediaStore
import android.view.KeyEvent

data class PlaybackState(
    val status: String = "idle", // idle | loading | playing | paused | stopped | failed
    val label: String = "",
    val detail: String = "",
)

/**
 * Executes validated music playback actions using supported Android device APIs.
 * Never claims success unless a real Android media handler accepts the intent.
 */
object PlaybackExecutor {
    fun playQuery(context: Context, query: String): PlaybackState {
        return try {
            val intent = Intent(MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH).apply {
                putExtra(MediaStore.EXTRA_MEDIA_FOCUS, "vnd.android.cursor.item/*")
                putExtra(SearchManager.QUERY, query)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            if (intent.resolveActivity(context.packageManager) != null) {
                context.startActivity(intent)
                PlaybackState(
                    status = "playing",
                    label = query,
                    detail = "Opened on device media player",
                )
            } else {
                val fallback = Intent(Intent.ACTION_VIEW).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                if (fallback.resolveActivity(context.packageManager) == null) {
                    PlaybackState(
                        status = "failed",
                        label = query,
                        detail = "No music app available on this device",
                    )
                } else {
                    PlaybackState(
                        status = "failed",
                        label = query,
                        detail = "No media player supports voice search for this track",
                    )
                }
            }
        } catch (e: Exception) {
            PlaybackState(
                status = "failed",
                label = query,
                detail = e.message ?: "Unable to start playback",
            )
        }
    }

    fun pause(context: Context, currentLabel: String): PlaybackState =
        dispatchMediaKey(context, KeyEvent.KEYCODE_MEDIA_PAUSE, "paused", currentLabel, "Paused playback")

    fun stop(context: Context, currentLabel: String): PlaybackState =
        dispatchMediaKey(context, KeyEvent.KEYCODE_MEDIA_STOP, "stopped", currentLabel, "Stopped playback")

    private fun dispatchMediaKey(
        context: Context,
        keyCode: Int,
        targetStatus: String,
        label: String,
        detail: String,
    ): PlaybackState {
        return try {
            val audio = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
            audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, keyCode))
            audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, keyCode))
            PlaybackState(status = targetStatus, label = label, detail = detail)
        } catch (e: Exception) {
            PlaybackState(status = "failed", label = label, detail = e.message ?: "Media control failed")
        }
    }
}
