package com.sakhie.mother

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.net.Uri
import android.os.Build
import android.view.KeyEvent
import androidx.core.app.NotificationCompat
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.util.concurrent.TimeUnit

data class PlaybackState(
    val status: String = "idle", // idle | loading | playing | paused | stopped | failed
    val label: String = "",
    val detail: String = "",
)

/**
 * Resolves the top playable YouTube video for a voice query and launches it directly
 * via the YouTube app (vnd.youtube:<id>) so playback starts immediately without showing
 * a manual search results list.
 */
object PlaybackExecutor {
    private val http = OkHttpClient.Builder()
        .connectTimeout(5, TimeUnit.SECONDS)
        .readTimeout(6, TimeUnit.SECONDS)
        .build()

    private val videoIdRegex = Regex("\"videoId\":\"([A-Za-z0-9_-]{11})\"")
    private const val CHANNEL_ID = "sakhie_playback"
    private const val NOTIFICATION_ID = 4401

    private fun showPlayingNotification(context: Context, label: String) {
        try {
            val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val channel = NotificationChannel(
                    CHANNEL_ID,
                    "Music & Voice Return",
                    NotificationManager.IMPORTANCE_LOW,
                )
                nm.createNotificationChannel(channel)
            }
            val returnIntent = Intent(context, MainActivity::class.java).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or Intent.FLAG_ACTIVITY_SINGLE_TOP)
            }
            val pending = PendingIntent.getActivity(
                context,
                0,
                returnIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            val notification = NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(android.R.drawable.ic_btn_speak_now)
                .setContentTitle("Playing: $label")
                .setContentText("Say 'stop the music' or tap to return")
                .setOngoing(true)
                .setContentIntent(pending)
                .addAction(android.R.drawable.ic_media_pause, "Back to App", pending)
                .build()
            nm.notify(NOTIFICATION_ID, notification)
        } catch (_: Exception) {
            // Permission may not be granted on Android 13+; voice return still works
        }
    }

    private fun clearPlayingNotification(context: Context) {
        try {
            val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            nm.cancel(NOTIFICATION_ID)
        } catch (_: Exception) {
        }
    }

    private fun bringAppToFront(context: Context, stoppedPlayback: Boolean = false) {
        try {
            val intent = Intent(context, MainActivity::class.java).apply {
                addFlags(
                    Intent.FLAG_ACTIVITY_NEW_TASK or
                        Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or
                        Intent.FLAG_ACTIVITY_SINGLE_TOP
                )
                if (stoppedPlayback) {
                    putExtra("stopped_playback", true)
                }
            }
            context.startActivity(intent)
        } catch (_: Exception) {
        }
    }

    private fun resolveFirstYouTubeVideoId(query: String): String? {
        return try {
            val encoded = Uri.encode(query)
            val req = Request.Builder()
                .url("https://www.youtube.com/results?search_query=$encoded")
                .header(
                    "User-Agent",
                    "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
                )
                .build()
            http.newCall(req).execute().use { res ->
                if (!res.isSuccessful) return@use null
                val html = res.body?.string().orEmpty()
                videoIdRegex.find(html)?.groupValues?.getOrNull(1)
            }
        } catch (_: Exception) {
            null
        }
    }

    suspend fun playQuery(context: Context, query: String, preResolvedVideoId: String? = null): PlaybackState {
        val videoId = preResolvedVideoId?.takeIf { it.length == 11 }
            ?: withContext(Dispatchers.IO) {
                resolveFirstYouTubeVideoId(query)
            }
        return withContext(Dispatchers.Main) {
            try {
                if (!videoId.isNullOrBlank()) {
                    val appIntent = Intent(
                        Intent.ACTION_VIEW,
                        Uri.parse("vnd.youtube:$videoId"),
                    ).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    try {
                        context.startActivity(appIntent)
                        showPlayingNotification(context, query)
                        FloatingBubbleService.show(context)
                        return@withContext PlaybackState(
                            status = "playing",
                            label = query,
                            detail = "Playing in YouTube ($videoId)",
                        )
                    } catch (_: Exception) {
                        // Fall back to HTTPS watch URL
                        val webIntent = Intent(
                            Intent.ACTION_VIEW,
                            Uri.parse("https://www.youtube.com/watch?v=$videoId"),
                        ).apply {
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        context.startActivity(webIntent)
                        showPlayingNotification(context, query)
                        FloatingBubbleService.show(context)
                        return@withContext PlaybackState(
                            status = "playing",
                            label = query,
                            detail = "Playing in browser ($videoId)",
                        )
                    }
                }

                // Fallback: open search results if videoId could not be resolved
                val encoded = Uri.encode(query)
                val searchIntent = Intent(
                    Intent.ACTION_VIEW,
                    Uri.parse("https://www.youtube.com/results?search_query=$encoded"),
                ).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.startActivity(searchIntent)
                PlaybackState(
                    status = "playing",
                    label = query,
                    detail = "Opened YouTube search",
                )
            } catch (e: Exception) {
                PlaybackState(
                    status = "failed",
                    label = query,
                    detail = e.message ?: "Unable to start playback",
                )
            }
        }
    }

    fun pause(context: Context, currentLabel: String): PlaybackState =
        dispatchMediaKey(context, KeyEvent.KEYCODE_MEDIA_PAUSE, "paused", currentLabel, "Paused playback")

    fun stop(context: Context, currentLabel: String): PlaybackState {
        // Force foreground media apps like YouTube to yield audio focus first, then dispatch pause & stop
        try {
            val audio = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
            @Suppress("DEPRECATION")
            val focusReq = audio.requestAudioFocus(
                null,
                AudioManager.STREAM_MUSIC,
                AudioManager.AUDIOFOCUS_GAIN_TRANSIENT,
            )
            if (focusReq == AudioManager.AUDIOFOCUS_REQUEST_GRANTED) {
                @Suppress("DEPRECATION")
                audio.abandonAudioFocus(null)
            }
        } catch (_: Exception) {
        }
        dispatchMediaKey(context, KeyEvent.KEYCODE_MEDIA_PAUSE, "stopped", currentLabel, "Stopped playback")
        val stopped = dispatchMediaKey(context, KeyEvent.KEYCODE_MEDIA_STOP, "stopped", currentLabel, "Stopped playback")
        clearPlayingNotification(context)
        FloatingBubbleService.hide(context)
        bringAppToFront(context, stoppedPlayback = true)
        return stopped
    }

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
