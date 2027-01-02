package com.sakhie.mother

import android.util.Log
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import com.sakhie.mother.ui.SakhiePalette
import com.voqalize.android.VoqalizeClient
import com.voqalize.avatar.AvatarView

/**
 * Real-time avatar states driven by actual VoqalizeEvent callbacks.
 */
enum class MagaAvatarState {
    IDLE,
    LISTENING,
    THINKING,
    SPEAKING,
    INTERRUPTED,
    DISCONNECTED,
}

const val DEFAULT_AVATAR_CHARACTER = "rohan"

/**
 * Renders Voqalize's native real-time lip-synced AvatarView bound directly
 * to the existing VoqalizeClient WebRTC session (zero extra video stream or audio path).
 *
 * Clean, uncluttered presentation with zero overlay pills on top of the face.
 * Gracefully falls back to the portrait drawable when offline, loading, or on failure.
 */
@Composable
fun MagaAvatarPanel(
    voiceClient: VoqalizeClient,
    isConnected: Boolean,
    avatarState: MagaAvatarState,
    characterName: String = DEFAULT_AVATAR_CHARACTER,
    modifier: Modifier = Modifier,
) {
    var avatarDrawing by remember(isConnected, characterName) { mutableStateOf(false) }
    var avatarFailed by remember(isConnected, characterName) { mutableStateOf(false) }
    var activeView by remember { mutableStateOf<AvatarView?>(null) }

    DisposableEffect(isConnected, characterName) {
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
            if (isConnected && !avatarFailed) {
                AndroidView(
                    modifier = Modifier.fillMaxSize(),
                    factory = { ctx ->
                        AvatarView(ctx, voiceClient, characterName).apply {
                            onDrawing = { state ->
                                Log.i("MagaAvatar", "onDrawing char=$characterName state=$state status=${status()}")
                                avatarDrawing = true
                            }
                            onFailed = { reason ->
                                Log.w("MagaAvatar", "onFailed char=$characterName reason=$reason")
                                avatarFailed = true
                                avatarDrawing = false
                            }
                            activeView = this
                        }
                    },
                )
            }

            if (!isConnected || !avatarDrawing || avatarFailed) {
                Image(
                    painter = painterResource(id = R.drawable.maga_avatar),
                    contentDescription = "AI companion",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize(),
                )
            }
        }
    }
}
