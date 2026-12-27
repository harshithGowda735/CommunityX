package com.sakhie.mother

import android.Manifest
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.voqalize.sdk.VoqalizeClient
import com.voqalize.sdk.VoqalizeOptions
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

class MainActivity : ComponentActivity() {
    private val http = OkHttpClient()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val status = mutableStateOf("Tap to start")
        val voiceClient = VoqalizeClient(this, VoqalizeOptions())
        val micPermission = registerForActivityResult(
            ActivityResultContracts.RequestPermission()
        ) { granted ->
            if (granted) startVoice(status, voiceClient)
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
                Button(onClick = {
                    micPermission.launch(Manifest.permission.RECORD_AUDIO)
                }) {
                    Text("Talk to Sakhie")
                }
            }
        }
    }

    private fun startVoice(
        status: androidx.compose.runtime.MutableState<String>,
        voiceClient: VoqalizeClient
    ) {
        CoroutineScope(Dispatchers.IO).launch {
            try {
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
                        status.value = "Unable to start voice session"
                        return@use
                    }
                    val session = JSONObject(response.body?.string().orEmpty())
                    voiceClient.connect(session, enableMic = true, enableCamera = false)
                    status.value = "Connected"
                }
            } catch (error: Exception) {
                status.value = "Connection failed: ${error.message}"
            }
        }
    }
}
