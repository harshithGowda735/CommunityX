package com.sakhie.mother

import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.IBinder
import android.provider.Settings
import android.util.TypedValue
import android.view.Gravity
import android.view.MotionEvent
import android.view.WindowManager
import android.widget.ImageView
import kotlin.math.abs

/**
 * Floating side bubble drawn over YouTube and other apps (requires SYSTEM_ALERT_WINDOW).
 * Tapping the bubble stops playback and brings Sakhie back to the foreground.
 */
class FloatingBubbleService : Service() {
    private var windowManager: WindowManager? = null
    private var bubbleView: ImageView? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        if (!Settings.canDrawOverlays(this)) {
            stopSelf()
            return
        }
        windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager

        val sizePx = dp(58)
        val padPx = dp(14)
        val icon = ImageView(this).apply {
            setImageResource(android.R.drawable.ic_btn_speak_now)
            setColorFilter(Color.WHITE)
            setPadding(padPx, padPx, padPx, padPx)
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.parseColor("#315746"))
                setStroke(dp(3), Color.parseColor("#E9BB73"))
            }
            contentDescription = "Tap to stop music and return to Sakhie"
            elevation = dp(8).toFloat()
        }

        val overlayType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }

        val params = WindowManager.LayoutParams(
            sizePx,
            sizePx,
            overlayType,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.TOP or Gravity.END
            x = dp(10)
            y = dp(240)
        }

        var initialY = 0
        var touchY = 0f
        var moved = false

        icon.setOnTouchListener { _, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    initialY = params.y
                    touchY = event.rawY
                    moved = false
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    val delta = (event.rawY - touchY).toInt()
                    if (abs(delta) > 10) moved = true
                    params.y = (initialY + delta).coerceAtLeast(dp(60))
                    try {
                        windowManager?.updateViewLayout(icon, params)
                    } catch (_: Exception) {
                    }
                    true
                }
                MotionEvent.ACTION_UP -> {
                    if (!moved) {
                        PlaybackExecutor.stop(applicationContext, "")
                        stopSelf()
                    }
                    true
                }
                else -> false
            }
        }

        bubbleView = icon
        try {
            windowManager?.addView(icon, params)
        } catch (_: Exception) {
            stopSelf()
        }
    }

    override fun onDestroy() {
        bubbleView?.let {
            try {
                windowManager?.removeView(it)
            } catch (_: Exception) {
            }
        }
        bubbleView = null
        super.onDestroy()
    }

    private fun dp(value: Int): Int =
        TypedValue.applyDimension(
            TypedValue.COMPLEX_UNIT_DIP,
            value.toFloat(),
            resources.displayMetrics,
        ).toInt()

    companion object {
        fun show(context: Context) {
            if (!Settings.canDrawOverlays(context)) return
            try {
                context.startService(Intent(context, FloatingBubbleService::class.java))
            } catch (_: Exception) {
            }
        }

        fun hide(context: Context) {
            try {
                context.stopService(Intent(context, FloatingBubbleService::class.java))
            } catch (_: Exception) {
            }
        }
    }
}
