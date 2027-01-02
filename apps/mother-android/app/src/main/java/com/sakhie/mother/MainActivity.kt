package com.sakhie.mother

import android.Manifest
import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.lifecycleScope
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
import com.sakhie.mother.actions.AndroidAction
import com.sakhie.mother.actions.AndroidActionGateway
import com.sakhie.mother.ui.SakhiePalette
import com.sakhie.mother.ui.SakhieTheme
import com.voqalize.android.VoqalizeClient
import com.voqalize.android.VoqalizeEvent
import com.voqalize.android.VoqalizeOptions
import com.voqalize.avatar.AvatarView
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.util.Calendar

private enum class MotherTab(val label: String) {
    HOME("Home"),
    REMINDERS("Reminders"),
    MEMORIES("Memories"),
}

private data class MotherReminder(
    val id: String,
    val title: String,
    val description: String,
    val status: String,
)

private data class MotherMemory(
    val id: String,
    val content: String,
    val category: String,
    val status: String,
)

class MainActivity : ComponentActivity() {
    private val http = OkHttpClient()
    private lateinit var voiceClient: VoqalizeClient
    private var statusTextState: MutableState<String>? = null
    private var isConnectedState: MutableState<Boolean>? = null
    private var isConnectingState: MutableState<Boolean>? = null

    private val prefs by lazy {
        getSharedPreferences("sakhie_pairing", Context.MODE_PRIVATE)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val caregiverName = mutableStateOf(prefs.getString("caregiver_name", null))
        val motherId = mutableStateOf(prefs.getString("mother_id", null))
        val motherToken = mutableStateOf(prefs.getString("mother_token", null))
        val motherName = mutableStateOf(prefs.getString("mother_name", "Amma") ?: "Amma")
        val selectedLanguage = mutableStateOf(prefs.getString("preferred_language", "kn-IN") ?: "kn-IN")
        val selectedCharacter = mutableStateOf(prefs.getString("avatar_character", DEFAULT_AVATAR_CHARACTER) ?: DEFAULT_AVATAR_CHARACTER)
        val statusText = mutableStateOf(
            caregiverName.value?.let { "Ready to talk with $it" } ?: "Tap below to scan your family QR code"
        )
        statusTextState = statusText
        val isConnected = mutableStateOf(false)
        val isConnecting = mutableStateOf(false)
        isConnectedState = isConnected
        isConnectingState = isConnecting
        val reminders = mutableStateOf<List<MotherReminder>>(emptyList())
        val memories = mutableStateOf<List<MotherMemory>>(emptyList())
        val memorySharing = mutableStateOf(false)
        val playbackState = mutableStateOf(PlaybackState())

        voiceClient = VoqalizeClient(this, VoqalizeOptions())
        val avatarState = mutableStateOf(MagaAvatarState.IDLE)
        // Preload selected Voqalize avatar assets so the companion appears immediately on connect
        try {
            AvatarView.preload(this, selectedCharacter.value)
        } catch (_: Exception) {
        }

        // Drive avatar state strictly from real VoqalizeEvent callbacks (no fake animation)
        lifecycleScope.launch(Dispatchers.Main) {
            voiceClient.events.collect { event ->
                when (event) {
                    is VoqalizeEvent.Ready -> avatarState.value = MagaAvatarState.LISTENING
                    is VoqalizeEvent.UserStartedSpeaking -> avatarState.value = MagaAvatarState.LISTENING
                    is VoqalizeEvent.UserStoppedSpeaking -> avatarState.value = MagaAvatarState.THINKING
                    is VoqalizeEvent.AgentStartedSpeaking -> avatarState.value = MagaAvatarState.SPEAKING
                    is VoqalizeEvent.AgentStoppedSpeaking -> avatarState.value = MagaAvatarState.LISTENING
                    is VoqalizeEvent.AgentInterrupted -> avatarState.value = MagaAvatarState.INTERRUPTED
                    is VoqalizeEvent.AgentStateChanged -> {
                        avatarState.value = when (event.agentState) {
                            VoqalizeClient.AgentState.Speaking -> MagaAvatarState.SPEAKING
                            VoqalizeClient.AgentState.Listening -> MagaAvatarState.LISTENING
                            else -> avatarState.value
                        }
                    }
                    is VoqalizeEvent.Disconnected -> {
                        isConnected.value = false
                        isConnecting.value = false
                        avatarState.value = MagaAvatarState.DISCONNECTED
                    }
                    is VoqalizeEvent.Error -> {
                        avatarState.value = MagaAvatarState.DISCONNECTED
                    }
                    else -> Unit
                }
            }
        }

        val micPermission = registerForActivityResult(
            ActivityResultContracts.RequestPermission()
        ) { granted ->
            if (granted) {
                startVoice(statusText, isConnected, isConnecting, voiceClient, motherId.value, caregiverName.value, selectedLanguage.value)
            } else {
                statusText.value = "Microphone permission is needed to talk."
            }
        }

        setContent {
            SakhieTheme {
                var activeTab by remember { mutableStateOf(MotherTab.HOME) }
                var editingMemory by remember { mutableStateOf<MotherMemory?>(null) }
                var forgettingMemory by remember { mutableStateOf<MotherMemory?>(null) }
                var editDraft by remember { mutableStateOf("") }

                LaunchedEffect(motherId.value, motherToken.value, activeTab) {
                    val mid = motherId.value
                    val tok = motherToken.value
                    if (!mid.isNullOrBlank() && !tok.isNullOrBlank()) {
                        refreshReminders(mid, tok, reminders)
                        refreshMemories(mid, tok, memories, memorySharing)
                    }
                }

                // Poll backend for authorized Gate 4 device actions (music.play/pause/stop)
                LaunchedEffect(motherId.value, motherToken.value) {
                    val mid = motherId.value
                    val tok = motherToken.value
                    if (!mid.isNullOrBlank() && !tok.isNullOrBlank()) {
                        while (true) {
                            pollAndExecuteActions(mid, tok, playbackState)
                            delay(4000)
                        }
                    }
                }

                // Continuously sync son-managed reminders so new/updated reminders
                // automatically schedule local AlarmManager voice alerts without switching tabs.
                LaunchedEffect(motherId.value, motherToken.value) {
                    val mid = motherId.value
                    val tok = motherToken.value
                    if (!mid.isNullOrBlank() && !tok.isNullOrBlank()) {
                        while (true) {
                            refreshReminders(mid, tok, reminders)
                            delay(12_000)
                        }
                    }
                }

                val greeting = timeGreeting(motherName.value)
                val who = caregiverName.value ?: "your family"

                Scaffold(
                    containerColor = SakhiePalette.Ivory,
                ) { innerPadding ->
                    Box(
                        modifier = Modifier
                            .fillMaxSize()
                            .padding(innerPadding)
                            .padding(horizontal = 20.dp, vertical = 18.dp),
                    ) {
                        HomeScreen(
                            voiceClient = voiceClient,
                            avatarState = avatarState.value,
                            selectedCharacter = selectedCharacter.value,
                            onSelectCharacter = { ch ->
                                selectedCharacter.value = ch
                                prefs.edit().putString("avatar_character", ch).apply()
                                try {
                                    AvatarView.preload(this@MainActivity, ch)
                                } catch (_: Exception) {
                                }
                            },
                            greeting = greeting,
                            caregiverName = caregiverName.value,
                            statusText = statusText.value,
                            isConnected = isConnected.value,
                            isConnecting = isConnecting.value,
                            nextReminder = reminders.value.firstOrNull { it.status == "scheduled" || it.status == "delivered" },
                            selectedLanguage = selectedLanguage.value,
                            onSelectLanguage = { lang ->
                                selectedLanguage.value = lang
                                prefs.edit().putString("preferred_language", lang).apply()
                            },
                            playbackState = playbackState.value,
                            onStopPlayback = {
                                playbackState.value = PlaybackExecutor.stop(this@MainActivity, playbackState.value.label)
                                resetStaleVoiceSession("Music stopped. Tap to talk again.")
                            },
                            onTalkClick = { micPermission.launch(Manifest.permission.RECORD_AUDIO) },
                            onEndClick = { endVoice(statusText, isConnected, voiceClient, caregiverName.value) },
                            onScanQrClick = { scanFamilyQr(statusText, caregiverName, motherId, motherToken, motherName) },
                        )
                    }
                }

                editingMemory?.let { mem ->
                    AlertDialog(
                        onDismissRequest = { editingMemory = null },
                        title = { Text("Change what I remember") },
                        text = {
                            OutlinedTextField(
                                value = editDraft,
                                onValueChange = { editDraft = it },
                                modifier = Modifier.fillMaxWidth(),
                                minLines = 2,
                            )
                        },
                        confirmButton = {
                            Button(
                                onClick = {
                                    val mid = motherId.value
                                    val tok = motherToken.value
                                    if (!mid.isNullOrBlank() && !tok.isNullOrBlank() && editDraft.isNotBlank()) {
                                        correctMemory(mid, tok, mem.id, editDraft.trim(), memories, memorySharing)
                                    }
                                    editingMemory = null
                                },
                            ) {
                                Text("Save")
                            }
                        },
                        dismissButton = {
                            TextButton(onClick = { editingMemory = null }) { Text("Cancel") }
                        },
                    )
                }

                forgettingMemory?.let { mem ->
                    AlertDialog(
                        onDismissRequest = { forgettingMemory = null },
                        title = { Text("Forget this memory?") },
                        text = {
                            Text("Are you sure you want me to stop remembering:\n\n\"${mem.content}\"")
                        },
                        confirmButton = {
                            Button(
                                colors = ButtonDefaults.buttonColors(containerColor = SakhiePalette.AlertRed),
                                onClick = {
                                    val mid = motherId.value
                                    val tok = motherToken.value
                                    if (!mid.isNullOrBlank() && !tok.isNullOrBlank()) {
                                        forgetMemory(mid, tok, mem.id, memories, memorySharing)
                                    }
                                    forgettingMemory = null
                                },
                            ) {
                                Text("Yes, forget")
                            }
                        },
                        dismissButton = {
                            TextButton(onClick = { forgettingMemory = null }) { Text("Keep it") }
                        },
                    )
                }
            }
        }
    }

    override fun onNewIntent(intent: android.content.Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (intent.getBooleanExtra("stopped_playback", false)) {
            intent.removeExtra("stopped_playback")
            resetStaleVoiceSession("Music stopped. Tap to talk again.")
        }
    }

    private fun resetStaleVoiceSession(message: String) {
        lifecycleScope.launch(Dispatchers.Main) {
            try {
                if (::voiceClient.isInitialized) {
                    voiceClient.disconnect()
                }
            } catch (_: Exception) {
            }
            isConnectingState?.value = false
            isConnectedState?.value = false
            statusTextState?.value = message
        }
    }

    override fun onResume() {
        super.onResume()
        if (intent?.getBooleanExtra("stopped_playback", false) == true) {
            intent.removeExtra("stopped_playback")
            resetStaleVoiceSession("Music stopped. Tap to talk again.")
            return
        }
        // Detect return from Uber once without auto-activating the microphone
        if (prefs.getBoolean("travel_handoff_pending", false)) {
            prefs.edit().putBoolean("travel_handoff_pending", false).apply()
            statusTextState?.value = "Welcome back from Uber. Tap the button to share the fare or outcome."
        }
    }

    override fun onDestroy() {
        if (::voiceClient.isInitialized) {
            voiceClient.release()
        }
        super.onDestroy()
    }

    private fun apiBase(): String =
        prefs.getString("api_base_url", null)?.takeIf { it.isNotBlank() }?.trimEnd('/')
            ?: BuildConfig.SAKHIE_API_BASE_URL.trimEnd('/')

    private suspend fun pollAndExecuteActions(
        motherId: String,
        token: String,
        playbackOut: MutableState<PlaybackState>,
    ) = withContext(Dispatchers.IO) {
        try {
            val req = Request.Builder()
                .url("${apiBase()}/api/v1/actions/pending?mother_id=$motherId")
                .header("Authorization", "Bearer $token")
                .build()
            http.newCall(req).execute().use { res ->
                if (!res.isSuccessful) return@use
                val items = JSONObject(res.body?.string().orEmpty()).optJSONArray("items") ?: JSONArray()
                if (items.length() == 0) return@use

                // Execute only the latest action in a burst; mark older queued items skipped/stopped
                val latestIndex = items.length() - 1
                for (i in 0 until latestIndex) {
                    val staleId = items.getJSONObject(i).getString("id")
                    reportActionStatus(token, staleId, "stopped", "Superseded by newer request")
                }

                val obj = items.getJSONObject(latestIndex)
                val actionId = obj.getString("id")
                val actionType = obj.getString("action_type")
                val args = obj.optJSONObject("arguments") ?: JSONObject()

                reportActionStatus(token, actionId, "loading", "Starting on device")
                val action = AndroidAction(
                    id = actionId,
                    type = actionType,
                    parameters = args,
                )
                val gatewayResult = AndroidActionGateway.execute(
                    this@MainActivity,
                    action,
                    currentMediaLabel = playbackOut.value.label,
                )
                val mappedStatus = when (gatewayResult.status) {
                    "playing", "paused", "stopped", "completed", "failed", "loading" -> gatewayResult.status
                    else -> "failed"
                }
                if (actionType.startsWith("music.") || actionType.startsWith("media.")) {
                    withContext(Dispatchers.Main) {
                        playbackOut.value = PlaybackState(
                            status = mappedStatus,
                            label = gatewayResult.label.ifBlank { gatewayResult.message },
                            detail = gatewayResult.message,
                        )
                    }
                }
                reportActionStatus(token, actionId, mappedStatus, gatewayResult.message)
            }
        } catch (_: Exception) {
            // Stay quiet when offline
        }
    }

    private fun reportActionStatus(token: String, actionId: String, status: String, detail: String) {
        try {
            val body = JSONObject()
                .put("status", status)
                .put("result_detail", detail)
                .toString()
                .toRequestBody("application/json".toMediaType())
            val req = Request.Builder()
                .url("${apiBase()}/api/v1/actions/$actionId/status")
                .header("Authorization", "Bearer $token")
                .post(body)
                .build()
            http.newCall(req).execute().close()
        } catch (_: Exception) {
        }
    }

    private fun refreshReminders(
        motherId: String,
        token: String,
        out: MutableState<List<MotherReminder>>,
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                val req = Request.Builder()
                    .url("${apiBase()}/api/v1/reminders?mother_id=$motherId")
                    .header("Authorization", "Bearer $token")
                    .build()
                http.newCall(req).execute().use { res ->
                    if (!res.isSuccessful) return@use
                    val arr = JSONArray(res.body?.string().orEmpty())
                    ReminderScheduler.syncFromBackendArray(this@MainActivity, arr)
                    val list = buildList {
                        for (i in 0 until arr.length()) {
                            val obj = arr.getJSONObject(i)
                            val st = obj.optString("status")
                            if (st != "cancelled" && st != "paused") {
                                add(
                                    MotherReminder(
                                        id = obj.getString("id"),
                                        title = obj.getString("title"),
                                        description = obj.optString("description", ""),
                                        status = st,
                                    )
                                )
                            }
                        }
                    }
                    withContext(Dispatchers.Main) { out.value = list }
                }
            } catch (_: Exception) {
                // Keep existing state when offline
            }
        }
    }

    private fun refreshMemories(
        motherId: String,
        token: String,
        out: MutableState<List<MotherMemory>>,
        sharingOut: MutableState<Boolean>,
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                val req = Request.Builder()
                    .url("${apiBase()}/api/v1/memories?mother_id=$motherId")
                    .header("Authorization", "Bearer $token")
                    .build()
                http.newCall(req).execute().use { res ->
                    if (!res.isSuccessful) return@use
                    val body = JSONObject(res.body?.string().orEmpty())
                    val arr = body.optJSONArray("items") ?: JSONArray()
                    val list = buildList {
                        for (i in 0 until arr.length()) {
                            val obj = arr.getJSONObject(i)
                            add(
                                MotherMemory(
                                    id = obj.getString("id"),
                                    content = obj.getString("content"),
                                    category = obj.optString("category", "preference"),
                                    status = obj.optString("status", "confirmed"),
                                )
                            )
                        }
                    }
                    withContext(Dispatchers.Main) { out.value = list }
                }
                val consentReq = Request.Builder()
                    .url("${apiBase()}/api/v1/mothers/$motherId/consent")
                    .header("Authorization", "Bearer $token")
                    .build()
                http.newCall(consentReq).execute().use { res ->
                    if (!res.isSuccessful) return@use
                    val perms = JSONObject(res.body?.string().orEmpty()).optJSONObject("permissions")
                    val enabled = perms?.optBoolean("memory_sharing", false) ?: false
                    withContext(Dispatchers.Main) { sharingOut.value = enabled }
                }
            } catch (_: Exception) {
                // Keep existing state when offline
            }
        }
    }

    private fun updateMemorySharing(
        motherId: String,
        token: String,
        enabled: Boolean,
        sharingOut: MutableState<Boolean>,
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                val body = JSONObject().put("memory_sharing", enabled).toString()
                    .toRequestBody("application/json".toMediaType())
                val req = Request.Builder()
                    .url("${apiBase()}/api/v1/mothers/$motherId/consent")
                    .header("Authorization", "Bearer $token")
                    .put(body)
                    .build()
                http.newCall(req).execute().use { res ->
                    if (res.isSuccessful) {
                        withContext(Dispatchers.Main) { sharingOut.value = enabled }
                    }
                }
            } catch (_: Exception) {
            }
        }
    }

    private fun confirmMemory(
        motherId: String,
        token: String,
        memoryId: String,
        out: MutableState<List<MotherMemory>>,
        sharingOut: MutableState<Boolean>,
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                val body = JSONObject().put("supersede_existing", true).toString()
                    .toRequestBody("application/json".toMediaType())
                val req = Request.Builder()
                    .url("${apiBase()}/api/v1/memories/$memoryId/confirm")
                    .header("Authorization", "Bearer $token")
                    .post(body)
                    .build()
                http.newCall(req).execute().close()
                refreshMemories(motherId, token, out, sharingOut)
            } catch (_: Exception) {
            }
        }
    }

    private fun correctMemory(
        motherId: String,
        token: String,
        memoryId: String,
        content: String,
        out: MutableState<List<MotherMemory>>,
        sharingOut: MutableState<Boolean>,
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                val body = JSONObject().put("content", content).toString()
                    .toRequestBody("application/json".toMediaType())
                val req = Request.Builder()
                    .url("${apiBase()}/api/v1/memories/$memoryId")
                    .header("Authorization", "Bearer $token")
                    .patch(body)
                    .build()
                http.newCall(req).execute().close()
                refreshMemories(motherId, token, out, sharingOut)
            } catch (_: Exception) {
            }
        }
    }

    private fun forgetMemory(
        motherId: String,
        token: String,
        memoryId: String,
        out: MutableState<List<MotherMemory>>,
        sharingOut: MutableState<Boolean>,
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                val body = JSONObject().put("confirmed", true).toString()
                    .toRequestBody("application/json".toMediaType())
                val req = Request.Builder()
                    .url("${apiBase()}/api/v1/memories/$memoryId/forget")
                    .header("Authorization", "Bearer $token")
                    .post(body)
                    .build()
                http.newCall(req).execute().close()
                refreshMemories(motherId, token, out, sharingOut)
            } catch (_: Exception) {
            }
        }
    }

    private fun scanFamilyQr(
        status: MutableState<String>,
        caregiverName: MutableState<String?>,
        motherId: MutableState<String?>,
        motherToken: MutableState<String?>,
        motherName: MutableState<String>,
    ) {
        val scanner = GmsBarcodeScanning.getClient(this)
        status.value = "Opening camera to scan family QR..."
        scanner.startScan()
            .addOnSuccessListener { barcode ->
                redeemQrPayload(barcode.rawValue.orEmpty(), status, caregiverName, motherId, motherToken, motherName)
            }
            .addOnCanceledListener {
                status.value = "QR scan cancelled"
            }
            .addOnFailureListener { e ->
                status.value = "Could not open QR scanner: ${e.message}"
            }
    }

    private fun redeemQrPayload(
        raw: String,
        status: MutableState<String>,
        caregiverName: MutableState<String?>,
        motherId: MutableState<String?>,
        motherToken: MutableState<String?>,
        motherName: MutableState<String>,
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                val parsed = JSONObject(raw)
                val pairingCode = parsed.optString("pairing_code")
                val apiBase = parsed.optString("api_base_url")
                    .ifBlank { BuildConfig.SAKHIE_API_BASE_URL }
                    .trimEnd('/')
                if (pairingCode.isBlank()) {
                    withContext(Dispatchers.Main) { status.value = "That QR code is not a family pairing code." }
                    return@launch
                }
                withContext(Dispatchers.Main) { status.value = "Connecting to your family..." }
                val body = JSONObject()
                    .put("pairing_code", pairingCode)
                    .toString()
                    .toRequestBody("application/json".toMediaType())
                val request = Request.Builder()
                    .url("$apiBase/api/v1/families/pair-by-qr")
                    .post(body)
                    .build()
                http.newCall(request).execute().use { response ->
                    val text = response.body?.string().orEmpty()
                    if (!response.isSuccessful) {
                        withContext(Dispatchers.Main) { status.value = "Pairing could not finish (${response.code})." }
                        return@use
                    }
                    val json = JSONObject(text)
                    val token = json.getString("access_token")
                    val motherObj = json.getJSONObject("mother")
                    val cgObj = json.getJSONObject("caregiver")
                    val mId = motherObj.getString("id")
                    val mName = motherObj.optString("display_name", "Amma")
                    val cgName = cgObj.getString("display_name")

                    prefs.edit()
                        .putString("mother_token", token)
                        .putString("mother_id", mId)
                        .putString("mother_name", mName)
                        .putString("caregiver_name", cgName)
                        .putString("api_base_url", apiBase)
                        .apply()

                    withContext(Dispatchers.Main) {
                        motherId.value = mId
                        motherToken.value = token
                        motherName.value = mName
                        caregiverName.value = cgName
                        status.value = "Ready to talk with $cgName"
                    }
                }
            } catch (error: Exception) {
                withContext(Dispatchers.Main) { status.value = "Could not connect: ${error.message}" }
            }
        }
    }

    private fun startVoice(
        status: MutableState<String>,
        isConnected: MutableState<Boolean>,
        isConnecting: MutableState<Boolean>,
        voiceClient: VoqalizeClient,
        motherId: String?,
        caregiverName: String?,
        preferredLanguage: String,
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            // Clear the Uber return banner once Maa explicitly starts a voice call
            prefs.edit().putBoolean("travel_handoff_pending", false).apply()
            withContext(Dispatchers.Main) {
                isConnecting.value = true
                status.value = "Connecting..."
            }
            try {
                val initObj = JSONObject()
                    .put("user_id", motherId ?: "mother-1")
                    .put("preferred_language", preferredLanguage)
                if (!motherId.isNullOrBlank()) initObj.put("mother_id", motherId)
                if (!caregiverName.isNullOrBlank()) initObj.put("caregiver_name", caregiverName)
                SakhieAccessibilityService.currentForegroundPackage?.let {
                    initObj.put("foreground_app", it)
                }
                intent?.getStringExtra("activation_source")?.let {
                    initObj.put("activation_source", it)
                }

                val body = JSONObject().put("init", initObj).toString()
                    .toRequestBody("application/json".toMediaType())
                val reqBuilder = Request.Builder()
                    .url("${apiBase()}/api/v1/voice/start")
                    .post(body)
                prefs.getString("mother_token", null)
                    ?.takeIf { it.isNotBlank() }
                    ?.let { reqBuilder.header("Authorization", "Bearer $it") }
                val request = reqBuilder.build()
                http.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) {
                        withContext(Dispatchers.Main) {
                            isConnecting.value = false
                            status.value = "Could not start the call (${response.code})."
                        }
                        return@use
                    }
                    val sessionJson = response.body?.string().orEmpty()
                    if (sessionJson.isBlank()) {
                        withContext(Dispatchers.Main) {
                            isConnecting.value = false
                            status.value = "Empty session returned."
                        }
                        return@use
                    }
                    withContext(Dispatchers.Main) {
                        voiceClient.connect(sessionJson, enableMic = true, enableCamera = false)
                        isConnecting.value = false
                        isConnected.value = true
                        status.value = caregiverName?.let { "Listening — talking with $it" } ?: "Listening..."
                    }
                }
            } catch (error: Exception) {
                withContext(Dispatchers.Main) {
                    isConnecting.value = false
                    isConnected.value = false
                    status.value = "Could not reach your family right now."
                }
            }
        }
    }

    private fun endVoice(
        status: MutableState<String>,
        isConnected: MutableState<Boolean>,
        voiceClient: VoqalizeClient,
        caregiverName: String?,
    ) {
        lifecycleScope.launch(Dispatchers.Main) {
            try {
                status.value = "Ending call..."
                voiceClient.disconnect()
                isConnected.value = false
                try {
                    AvatarView.preload(this@MainActivity, DEFAULT_AVATAR_CHARACTER)
                } catch (_: Exception) {
                }
                status.value = caregiverName?.let { "Call ended. Ready for $it" } ?: "Call ended."
            } catch (_: Exception) {
                isConnected.value = false
                status.value = "Call ended."
            }
        }
    }
}

private fun timeGreeting(name: String): String {
    val hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY)
    val salutation = when {
        hour < 12 -> "Good morning"
        hour < 17 -> "Good afternoon"
        else -> "Good evening"
    }
    return "$salutation, $name"
}

@Composable
private fun HomeScreen(
    voiceClient: VoqalizeClient,
    avatarState: MagaAvatarState,
    selectedCharacter: String,
    onSelectCharacter: (String) -> Unit,
    greeting: String,
    caregiverName: String?,
    statusText: String,
    isConnected: Boolean,
    isConnecting: Boolean,
    nextReminder: MotherReminder?,
    selectedLanguage: String,
    onSelectLanguage: (String) -> Unit,
    playbackState: PlaybackState,
    onStopPlayback: () -> Unit,
    onTalkClick: () -> Unit,
    onEndClick: () -> Unit,
    onScanQrClick: () -> Unit,
) {
    val pulse by rememberInfiniteTransition(label = "voicePulse").animateFloat(
        initialValue = 1f,
        targetValue = if (isConnected) 1.07f else 1f,
        animationSpec = infiniteRepeatable(tween(900), RepeatMode.Reverse),
        label = "scale",
    )

    Column(
        modifier = Modifier.fillMaxSize(),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.SpaceBetween,
    ) {
        Column(modifier = Modifier.fillMaxWidth()) {
            Text(
                text = caregiverName?.let { "Connected to $it" } ?: "Welcome home",
                style = MaterialTheme.typography.bodyMedium,
                color = SakhiePalette.HoneyText,
                fontWeight = FontWeight.Medium,
            )
            Spacer(modifier = Modifier.height(4.dp))
            Text(greeting, style = MaterialTheme.typography.headlineLarge)
            Spacer(modifier = Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("kn-IN" to "ಕನ್ನಡ", "hi-IN" to "हिंदी", "en-IN" to "English").forEach { (code, label) ->
                    val active = selectedLanguage == code
                    Surface(
                        onClick = { onSelectLanguage(code) },
                        shape = RoundedCornerShape(999.dp),
                        color = if (active) SakhiePalette.Botanical else SakhiePalette.SurfaceWarm,
                        border = BorderStroke(1.dp, if (active) SakhiePalette.Botanical else SakhiePalette.BorderWarm),
                    ) {
                        Text(
                            text = label,
                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 7.dp),
                            color = if (active) Color.White else SakhiePalette.Ink,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.SemiBold,
                        )
                    }
                }
            }
        }

        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            MagaAvatarPanel(
                voiceClient = voiceClient,
                isConnected = isConnected,
                characterName = selectedCharacter,
                avatarState = when {
                    isConnecting -> MagaAvatarState.THINKING
                    isConnected -> avatarState
                    else -> MagaAvatarState.IDLE
                },
            )
            Spacer(modifier = Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                SWITCHABLE_AVATAR_CHARACTERS.take(4).forEach { (id, label) ->
                    val active = selectedCharacter == id
                    Surface(
                        onClick = { onSelectCharacter(id) },
                        shape = RoundedCornerShape(999.dp),
                        color = if (active) SakhiePalette.Botanical else SakhiePalette.SurfaceWarm,
                        border = BorderStroke(1.dp, if (active) SakhiePalette.Botanical else SakhiePalette.BorderWarm),
                    ) {
                        Text(
                            text = label,
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                            color = if (active) Color.White else SakhiePalette.Ink,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.Medium,
                        )
                    }
                }
            }
            Spacer(modifier = Modifier.height(12.dp))
            Button(
                onClick = if (isConnected) onEndClick else onTalkClick,
                enabled = !isConnecting,
                modifier = Modifier
                    .scale(pulse)
                    .height(64.dp)
                    .semantics {
                        contentDescription = if (isConnected) "End Call" else "Start voice conversation"
                    },
                shape = RoundedCornerShape(999.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = if (isConnected) SakhiePalette.AlertRed else SakhiePalette.Botanical,
                    contentColor = Color.White,
                    disabledContainerColor = SakhiePalette.Botanical,
                    disabledContentColor = Color.White,
                ),
            ) {
                Text(
                    text = when {
                        isConnecting -> "Calling..."
                        isConnected -> "End Call"
                        caregiverName != null -> "Talk to $caregiverName"
                        else -> "Tap to Talk"
                    },
                    color = Color.White,
                    textAlign = TextAlign.Center,
                    fontSize = 18.sp,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.padding(horizontal = 24.dp),
                )
            }
            Spacer(modifier = Modifier.height(10.dp))
            Surface(
                shape = RoundedCornerShape(999.dp),
                color = SakhiePalette.SurfaceWarm,
                border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
            ) {
                Text(
                    text = statusText,
                    modifier = Modifier.padding(horizontal = 18.dp, vertical = 10.dp),
                    style = MaterialTheme.typography.bodyMedium,
                    color = SakhiePalette.Ink,
                )
            }
        }

        Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            if (playbackState.status != "idle") {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(20.dp),
                    colors = CardDefaults.cardColors(containerColor = SakhiePalette.BotanicalSoft),
                    border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = playbackState.status.replaceFirstChar { it.uppercase() },
                                fontSize = 13.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = if (playbackState.status == "failed") SakhiePalette.AlertRed else SakhiePalette.Botanical,
                            )
                            Text(
                                text = playbackState.label.ifBlank { playbackState.detail },
                                style = MaterialTheme.typography.bodyLarge,
                            )
                        }
                        if (playbackState.status == "playing" || playbackState.status == "loading") {
                            OutlinedButton(
                                onClick = onStopPlayback,
                                modifier = Modifier.height(48.dp),
                            ) {
                                Text("Stop", color = SakhiePalette.Botanical)
                            }
                        }
                    }
                }
            }

            if (nextReminder != null) {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(22.dp),
                    colors = CardDefaults.cardColors(containerColor = SakhiePalette.SurfaceWarm),
                    border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
                ) {
                    Column(modifier = Modifier.padding(18.dp)) {
                        Text(
                            text = "Today's gentle reminder",
                            style = MaterialTheme.typography.bodyMedium,
                            color = SakhiePalette.HoneyText,
                            fontWeight = FontWeight.Medium,
                        )
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(nextReminder.title, style = MaterialTheme.typography.titleLarge)
                        if (nextReminder.description.isNotBlank()) {
                            Spacer(modifier = Modifier.height(4.dp))
                            Text(nextReminder.description, style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
            }

            OutlinedButton(
                onClick = onScanQrClick,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(52.dp),
                shape = RoundedCornerShape(16.dp),
                border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
            ) {
                Text(
                    if (caregiverName == null) "Scan Family QR to Connect" else "Reconnect with Family QR",
                    color = SakhiePalette.Botanical,
                    fontWeight = FontWeight.SemiBold,
                )
            }
        }
    }
}

@Composable
private fun RemindersScreen(who: String, reminders: List<MotherReminder>) {
    Column(modifier = Modifier.fillMaxSize()) {
        Text("Your reminders", style = MaterialTheme.typography.headlineLarge)
        Spacer(modifier = Modifier.height(4.dp))
        Text(
            "Gently scheduled by $who. Just speak when you've completed one or ask to hear it again.",
            style = MaterialTheme.typography.bodyMedium,
        )
        Spacer(modifier = Modifier.height(16.dp))
        if (reminders.isEmpty()) {
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(22.dp),
                colors = CardDefaults.cardColors(containerColor = SakhiePalette.SurfaceWarm),
                border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
            ) {
                Text(
                    "No reminders right now. Enjoy your day!",
                    modifier = Modifier.padding(22.dp),
                    style = MaterialTheme.typography.bodyLarge,
                )
            }
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                items(reminders, key = { it.id }) { rem ->
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(22.dp),
                        colors = CardDefaults.cardColors(containerColor = SakhiePalette.SurfaceWarm),
                        border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
                    ) {
                        Column(modifier = Modifier.padding(18.dp)) {
                            Text(rem.title, style = MaterialTheme.typography.titleLarge)
                            if (rem.description.isNotBlank()) {
                                Spacer(modifier = Modifier.height(4.dp))
                                Text(rem.description, style = MaterialTheme.typography.bodyMedium)
                            }
                            Spacer(modifier = Modifier.height(8.dp))
                            Surface(
                                shape = RoundedCornerShape(999.dp),
                                color = if (rem.status == "acknowledged") SakhiePalette.BotanicalSoft else SakhiePalette.HoneySoft,
                            ) {
                                Text(
                                    text = when (rem.status) {
                                        "acknowledged" -> "Completed"
                                        "delivered" -> "Shared with you"
                                        "not_completed" -> "Not yet completed"
                                        else -> "Coming up"
                                    },
                                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 4.dp),
                                    color = if (rem.status == "acknowledged") SakhiePalette.Botanical else SakhiePalette.HoneyText,
                                    fontSize = 14.sp,
                                    fontWeight = FontWeight.Medium,
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun MemoriesScreen(
    who: String,
    memories: List<MotherMemory>,
    sharingEnabled: Boolean,
    paired: Boolean,
    onToggleSharing: (Boolean) -> Unit,
    onConfirm: (MotherMemory) -> Unit,
    onEdit: (MotherMemory) -> Unit,
    onForget: (MotherMemory) -> Unit,
) {
    Column(modifier = Modifier.fillMaxSize()) {
        Text("What I remember", style = MaterialTheme.typography.headlineLarge)
        Spacer(modifier = Modifier.height(4.dp))
        Text(
            "You always decide what to remember and what to share with $who.",
            style = MaterialTheme.typography.bodyMedium,
        )
        Spacer(modifier = Modifier.height(14.dp))

        if (paired) {
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = SakhiePalette.SurfaceWarm),
                border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Text("Share memories with $who", style = MaterialTheme.typography.bodyLarge, modifier = Modifier.weight(1f))
                    Switch(checked = sharingEnabled, onCheckedChange = onToggleSharing)
                }
            }
            Spacer(modifier = Modifier.height(14.dp))
        }

        if (memories.isEmpty()) {
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(22.dp),
                colors = CardDefaults.cardColors(containerColor = SakhiePalette.SurfaceWarm),
                border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
            ) {
                Text(
                    "Nothing saved yet. Tell me something you'd like me to remember during a call, and I'll always ask you first.",
                    modifier = Modifier.padding(22.dp),
                    style = MaterialTheme.typography.bodyLarge,
                )
            }
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                items(memories, key = { it.id }) { mem ->
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(22.dp),
                        colors = CardDefaults.cardColors(containerColor = SakhiePalette.SurfaceWarm),
                        border = BorderStroke(1.dp, SakhiePalette.BorderWarm),
                    ) {
                        Column(modifier = Modifier.padding(18.dp)) {
                            Surface(
                                shape = RoundedCornerShape(999.dp),
                                color = if (mem.status == "pending") SakhiePalette.HoneySoft else SakhiePalette.BotanicalSoft,
                            ) {
                                Text(
                                    text = if (mem.status == "pending") "Waiting for your okay" else "Remembered",
                                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 4.dp),
                                    color = if (mem.status == "pending") SakhiePalette.HoneyText else SakhiePalette.Botanical,
                                    fontSize = 13.sp,
                                    fontWeight = FontWeight.Medium,
                                )
                            }
                            Spacer(modifier = Modifier.height(8.dp))
                            Text(mem.content, style = MaterialTheme.typography.bodyLarge)
                            Spacer(modifier = Modifier.height(12.dp))
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                if (mem.status == "pending") {
                                    Button(
                                        onClick = { onConfirm(mem) },
                                        modifier = Modifier.height(48.dp),
                                        colors = ButtonDefaults.buttonColors(containerColor = SakhiePalette.Botanical),
                                    ) {
                                        Text("That's right")
                                    }
                                } else {
                                    OutlinedButton(
                                        onClick = { onEdit(mem) },
                                        modifier = Modifier.height(48.dp),
                                    ) {
                                        Text("Change this")
                                    }
                                }
                                OutlinedButton(
                                    onClick = { onForget(mem) },
                                    modifier = Modifier.height(48.dp),
                                    border = BorderStroke(1.dp, SakhiePalette.AlertRed),
                                ) {
                                    Text("Forget", color = SakhiePalette.AlertRed)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
