package com.sakhie.mother

import android.util.Log
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.widget.FrameLayout
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import com.sakhie.mother.ui.SakhiePalette
import com.voqalize.android.VoqalizeClient
import com.voqalize.avatar.AvatarView
import kotlinx.coroutines.delay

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

val SWITCHABLE_AVATAR_CHARACTERS = listOf(
    "rohan" to "Rohan",
    "aditya" to "Aditya",
    "karthik" to "Karthik",
    "nikhil" to "Nikhil",
    "priya" to "Priya",
    "kavya" to "Kavya",
)

/**
 * Renders Voqalize's native Vulkan real-time lip-synced AvatarView bound directly
 * to the existing VoqalizeClient WebRTC session (zero extra video stream or audio path).
 */
@Composable
fun MagaAvatarPanel(
    voiceClient: VoqalizeClient,
    isConnected: Boolean,
    avatarState: MagaAvatarState,
    characterName: String = DEFAULT_AVATAR_CHARACTER,
    modifier: Modifier = Modifier,
) {
    var avatarFailed by remember(isConnected, characterName) { mutableStateOf(false) }
    var activeView by remember { mutableStateOf<AvatarView?>(null) }

    val displayName = remember(characterName) {
        SWITCHABLE_AVATAR_CHARACTERS.firstOrNull { it.first == characterName }?.second
            ?: characterName.replaceFirstChar { it.uppercase() }
    }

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

    LaunchedEffect(isConnected, characterName, activeView) {
        if (isConnected) {
            delay(2000)
            Log.i("MagaAvatar", "status after 2s char=$characterName => ${activeView?.status()}")
        }
    }

    val borderColor = when (avatarState) {
        MagaAvatarState.LISTENING, MagaAvatarState.INTERRUPTED -> SakhiePalette.Botanical
        MagaAvatarState.THINKING -> SakhiePalette.Honey
        MagaAvatarState.SPEAKING -> SakhiePalette.Botanical
        else -> SakhiePalette.BorderWarm
    }

    Surface(
        modifier = modifier.size(width = 248.dp, height = 300.dp),
        shape = RoundedCornerShape(28.dp),
        color = SakhiePalette.SurfaceWarm,
        border = BorderStroke(2.5.dp, borderColor),
        shadowElevation = 6.dp,
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .clip(RoundedCornerShape(26.dp)),
            contentAlignment = Alignment.Center,
        ) {
            if (isConnected && !avatarFailed) {
                AndroidView(
                    modifier = Modifier.fillMaxSize(),
                    factory = { ctx ->
                        AvatarView(
                            context = ctx,
                            client = voiceClient,
                            character = characterName,
                            host = AvatarView.Host.TEXTURE,
                        ).apply {
                            layoutParams = FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT)
                            onDrawing = { state ->
                                Log.i("MagaAvatar", "onDrawing char=$characterName state=$state status=${status()}")
                            }
                            onFailed = { reason ->
                                Log.w("MagaAvatar", "onFailed char=$characterName reason=$reason")
                                avatarFailed = true
                            }
                            activeView = this
                        }
                    },
                )
            } else {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(20.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center,
                ) {
                    Text(
                        text = displayName,
                        fontSize = 24.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = SakhiePalette.Botanical,
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                    Text(
                        text = if (avatarFailed) {
                            "Avatar unavailable right now. Voice still works normally."
                        } else {
                            "Tap Talk below to start live lip-sync with $displayName."
                        },
                        fontSize = 13.sp,
                        color = SakhiePalette.Ink.copy(alpha = 0.7f),
                        textAlign = TextAlign.Center,
                    )
                }
            }
        }
    }
}
