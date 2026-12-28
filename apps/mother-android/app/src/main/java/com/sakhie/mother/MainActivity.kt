package com.sakhie.mother

import android.Manifest
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import com.voqalize.android.VoqalizeClient
import com.voqalize.android.VoqalizeOptions
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

class MainActivity : ComponentActivity() {
    private val http = OkHttpClient()
    private lateinit var voiceClient: VoqalizeClient

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val status = mutableStateOf("Tap to start")
        val isConnected = mutableStateOf(false)
        voiceClient = VoqalizeClient(this, VoqalizeOptions())
        val micPermission = registerForActivityResult(
            ActivityResultContracts.RequestPermission()
        ) { granted ->
            if (granted) startVoice(status, isConnected, voiceClient)
            else status.value = "Microphone permission is required"
        }

        setContent {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(24.dp),
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(status.value)
                Spacer(modifier = Modifier.height(16.dp))
                if (!isConnected.value) {
                    Button(onClick = {
                        micPermission.launch(Manifest.permission.RECORD_AUDIO)
                    }) {
                        Text("Talk to Sakhie")
                    }
                } else {
                    Button(onClick = {
                        endVoice(status, isConnected, voiceClient)
                    }) {
                        Text("End Call")
                    }
                }
            }
        }
    }

    override fun onDestroy() {
        if (::voiceClient.isInitialized) {
            voiceClient.release()
        }
        super.onDestroy()
    }

    private fun startVoice(
        status: androidx.compose.runtime.MutableState<String>,
        isConnected: androidx.compose.runtime.MutableState<Boolean>,
        voiceClient: VoqalizeClient
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                status.value = "Connecting..."
                val body = JSONObject()
                    .put("init", JSONObject().put("user_id", "mother-1"))
                    .toString()
                    .toRequestBody("application/json".toMediaType())
                val request = Request.Builder()
                    .url("${BuildConfig.SAKHIE_API_BASE_URL}/api/v1/voice/start")
                    .post(body)
                    .build()
                http.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) {
                        status.value = "Unable to start voice session (${response.code})"
                        return@use
                    }
                    val sessionJson = response.body?.string().orEmpty()
                    if (sessionJson.isBlank()) {
                        status.value = "Backend returned an empty session"
                        return@use
                    }
                    withContext(Dispatchers.Main) {
                        voiceClient.connect(sessionJson, enableMic = true, enableCamera = false)
                        isConnected.value = true
                        status.value = "Connected (${voiceClient.sessionId ?: "active"})"
                    }
                }
            } catch (error: Exception) {
                withContext(Dispatchers.Main) {
                    isConnected.value = false
                    status.value = "Connection failed: ${error.message}"
                }
            }
        }
    }

    private fun endVoice(
        status: androidx.compose.runtime.MutableState<String>,
        isConnected: androidx.compose.runtime.MutableState<Boolean>,
        voiceClient: VoqalizeClient
    ) {
        lifecycleScope.launch(Dispatchers.Main) {
            try {
                status.value = "Ending call..."
                voiceClient.disconnect()
                isConnected.value = false
                status.value = "Call ended"
            } catch (error: Exception) {
                isConnected.value = false
                status.value = "Disconnect failed: ${error.message}"
            }
        }
    }
}
