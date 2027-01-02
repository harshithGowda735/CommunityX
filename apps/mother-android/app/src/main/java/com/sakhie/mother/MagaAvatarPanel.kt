package com.sakhie.mother

import android.util.Log
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import com.sakhie.mother.ui.SakhiePalette
import com.voqalize.android.VoqalizeClient
import com.voqalize.avatar.AvatarView

/**
 * Real-time Maga avatar states driven by actual VoqalizeEvent callbacks.
 */
enum class MagaAvatarState(val badgeLabel: String) {
    IDLE("Ready"),
    LISTENING("Listening"),
    THINKING("Thinking…"),
    SPEAKING("Speaking"),
    INTERRUPTED("Listening"),
    DISCONNECTED("Offline"),
}

const val MAGA_AVATAR_CHARACTER = "rohan"

/**
 * Renders Voqalize's native real-time lip-synced AvatarView ("rohan") bound directly
 * to the existing VoqalizeClient WebRTC session (zero extra video stream or audio path).
 *
 * Gracefully falls back to the matching realistic Maga portrait drawable when
 * offline, connecting, before the first avatar frame arrives, or if rendering fails.
 */
@Composable
fun MagaAvatarPanel(
    voiceClient: VoqalizeClient,
    isConnected: Boolean,
    avatarState: MagaAvatarState,
    modifier: Modifier = Modifier,
) {
    var avatarDrawing by remember(isConnected) { mutableStateOf(false) }
    var avatarFailed by remember(isConnected) { mutableStateOf(false) }
    var activeView by remember { mutableStateOf<AvatarView?>(null) }

    DisposableEffect(isConnected) {
        onDispose {
            try {
                activeView?.destroy()
            } catch (e: Exception) {
                Log.w("MagaAvatar", "destroy warning: ${e.message}")
            }
            activeView = null
        }
    }

    val borderColor = when (avatarState) {
        MagaAvatarState.LISTENING, MagaAvatarState.INTERRUPTED -> SakhiePalette.Botanical
        MagaAvatarState.THINKING -> SakhiePalette.Honey
        MagaAvatarState.SPEAKING -> SakhiePalette.Botanical
        else -> SakhiePalette.BorderWarm
    }

    Surface(
        modifier = modifier.size(width = 236.dp, height = 276.dp),
        shape = RoundedCornerShape(28.dp),
        color = SakhiePalette.SurfaceWarm,
        border = BorderStroke(2.5.dp, borderColor),
        shadowElevation = 6.dp,
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .clip(RoundedCornerShape(26.dp)),
        ) {
            // Live native Voqalize AvatarView when voice session is connected and healthy
            if (isConnected && !avatarFailed) {
                AndroidView(
                    modifier = Modifier.fillMaxSize(),
                    factory = { ctx ->
                        AvatarView(ctx, voiceClient, MAGA_AVATAR_CHARACTER).apply {
                            onDrawing = { state ->
                                Log.i("MagaAvatar", "onDrawing state=$state status=${status()}")
                                avatarDrawing = true
                            }
                            onFailed = { reason ->
                                Log.w("MagaAvatar", "onFailed reason=$reason")
                                avatarFailed = true
                                avatarDrawing = false
                            }
                            activeView = this
                        }
                    },
                )
            }

            // Consistent realistic Maga portrait shown while offline/loading or on fallback
            if (!isConnected || !avatarDrawing || avatarFailed) {
                Image(
                    painter = painterResource(id = R.drawable.maga_avatar),
                    contentDescription = "Maga — your AI companion",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize(),
                )
            }

            // Subtle top-left name chip
            Surface(
                modifier = Modifier
                    .align(Alignment.TopStart)
                    .padding(10.dp),
                shape = RoundedCornerShape(999.dp),
                color = Color(0xCC19231B),
            ) {
                Text(
                    text = "Maga",
                    color = Color.White,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                )
            }

            // Live sync mode chip
            Surface(
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(10.dp),
                shape = RoundedCornerShape(999.dp),
                color = if (isConnected && avatarDrawing && !avatarFailed) SakhiePalette.Botanical else Color(0xCC19231B),
            ) {
                Text(
                    text = when {
                        isConnected && avatarDrawing && !avatarFailed -> "Live lip-sync"
                        isConnected && !avatarFailed -> "Loading…"
                        avatarFailed -> "Portrait"
                        else -> "Offline"
                    },
                    color = Color.White,
                    fontSize = 10.sp,
                    fontWeight = FontWeight.Medium,
                    modifier = Modifier.padding(horizontal = 9.dp, vertical = 4.dp),
                )
            }

            // Honest state pill at bottom driven by real VoqalizeEvent callbacks
            Surface(
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(bottom = 10.dp),
                shape = RoundedCornerShape(999.dp),
                color = Color(0xD919231B),
            ) {
                Text(
                    text = avatarState.badgeLabel,
                    color = Color.White,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier
                        .background(Color.Transparent)
                        .padding(horizontal = 14.dp, vertical = 5.dp),
                )
            }
        }
    }
}
