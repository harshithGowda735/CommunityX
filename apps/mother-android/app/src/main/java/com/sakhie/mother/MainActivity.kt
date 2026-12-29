package com.sakhie.mother

import android.Manifest
import android.content.Context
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
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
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

    private val prefs by lazy {
        getSharedPreferences("sakhie_pairing", Context.MODE_PRIVATE)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val caregiverName = mutableStateOf(prefs.getString("caregiver_name", null))
        val motherId = mutableStateOf(prefs.getString("mother_id", null))
        val status = mutableStateOf(
            caregiverName.value?.let { "Connected to $it" } ?: "Tap to start or scan family QR"
        )
        val isConnected = mutableStateOf(false)
        voiceClient = VoqalizeClient(this, VoqalizeOptions())

        val micPermission = registerForActivityResult(
            ActivityResultContracts.RequestPermission()
        ) { granted ->
            if (granted) startVoice(status, isConnected, voiceClient, motherId.value, caregiverName.value)
            else status.value = "Microphone permission is required"
        }

        setContent {
            val talkLabel = caregiverName.value?.let { "Talk to $it" } ?: "Talk"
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
                        Text(talkLabel)
                    }
                    Spacer(modifier = Modifier.height(12.dp))
                    OutlinedButton(onClick = {
                        scanFamilyQr(status, caregiverName, motherId)
                    }) {
                        Text(if (caregiverName.value == null) "Scan Family QR to Connect" else "Re-pair with Family QR")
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

    private fun scanFamilyQr(
        status: androidx.compose.runtime.MutableState<String>,
        caregiverName: androidx.compose.runtime.MutableState<String?>,
        motherId: androidx.compose.runtime.MutableState<String?>
    ) {
        val scanner = GmsBarcodeScanning.getClient(this)
        status.value = "Opening QR scanner..."
        scanner.startScan()
            .addOnSuccessListener { barcode ->
                val raw = barcode.rawValue.orEmpty()
                redeemQrPayload(raw, status, caregiverName, motherId)
            }
            .addOnCanceledListener {
                status.value = "QR scan cancelled"
            }
            .addOnFailureListener { e ->
                status.value = "QR scan failed: ${e.message}"
            }
    }

    private fun redeemQrPayload(
        raw: String,
        status: androidx.compose.runtime.MutableState<String>,
        caregiverName: androidx.compose.runtime.MutableState<String?>,
        motherId: androidx.compose.runtime.MutableState<String?>
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                val parsed = JSONObject(raw)
                val pairingCode = parsed.optString("pairing_code")
                val apiBase = parsed.optString("api_base_url")
                    .ifBlank { BuildConfig.SAKHIE_API_BASE_URL }
                    .trimEnd('/')
                if (pairingCode.isBlank()) {
                    status.value = "Invalid family QR code"
                    return@launch
                }
                status.value = "Connecting with family..."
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
                        status.value = "Pairing failed (${response.code})"
                        return@use
                    }
                    val json = JSONObject(text)
                    val token = json.getString("access_token")
                    val motherObj = json.getJSONObject("mother")
                    val cgObj = json.getJSONObject("caregiver")
                    val mId = motherObj.getString("id")
                    val cgName = cgObj.getString("display_name")

                    prefs.edit()
                        .putString("mother_token", token)
                        .putString("mother_id", mId)
                        .putString("caregiver_name", cgName)
                        .putString("api_base_url", apiBase)
                        .apply()

                    withContext(Dispatchers.Main) {
                        motherId.value = mId
                        caregiverName.value = cgName
                        status.value = "Connected to $cgName"
                    }
                }
            } catch (error: Exception) {
                status.value = "QR pairing error: ${error.message}"
            }
        }
    }

    private fun startVoice(
        status: androidx.compose.runtime.MutableState<String>,
        isConnected: androidx.compose.runtime.MutableState<Boolean>,
        voiceClient: VoqalizeClient,
        motherId: String?,
        caregiverName: String?
    ) {
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                status.value = "Connecting..."
                val initObj = JSONObject().put("user_id", motherId ?: "mother-1")
                if (!motherId.isNullOrBlank()) {
                    initObj.put("mother_id", motherId)
                }
                if (!caregiverName.isNullOrBlank()) {
                    initObj.put("caregiver_name", caregiverName)
                }
                val apiBase = prefs.getString("api_base_url", null)
                    ?.takeIf { it.isNotBlank() }
                    ?: BuildConfig.SAKHIE_API_BASE_URL
                val body = JSONObject()
                    .put("init", initObj)
                    .toString()
                    .toRequestBody("application/json".toMediaType())
                val request = Request.Builder()
                    .url("${apiBase.trimEnd('/')}/api/v1/voice/start")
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
                        status.value = caregiverName?.let { "Talking with $it" }
                            ?: "Connected (${voiceClient.sessionId ?: "active"})"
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
