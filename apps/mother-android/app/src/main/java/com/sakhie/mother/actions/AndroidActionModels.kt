package com.sakhie.mother.actions

import org.json.JSONObject

data class AndroidAction(
    val id: String,
    val type: String,
    val parameters: JSONObject,
    val requiresConfirmation: Boolean = false,
)

data class ActionResult(
    val status: String, // completed | playing | paused | stopped | failed | unsupported | permission_required
    val action: String,
    val message: String,
    val label: String = "",
)

enum class ActionPermission {
    NONE,
    OVERLAY,
    ACCESSIBILITY,
    MICROPHONE,
}
