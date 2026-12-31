package com.sakhie.mother

import android.accessibilityservice.AccessibilityService
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

/**
 * Restricted opt-in AccessibilityService for Sakhie Everywhere.
 *
 * Privacy boundaries:
 * - Never collects passwords, OTPs, PINs, or financial credentials.
 * - Never performs background screenshots or covert screen monitoring.
 * - Never sends arbitrary screen contents to Groq or the backend.
 * - Tracks only the foreground package name and performs explicit requested actions.
 */
class SakhieAccessibilityService : AccessibilityService() {
    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event?.eventType == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) {
            val pkg = event.packageName?.toString()
            if (!pkg.isNullOrBlank()) {
                currentForegroundPackage = pkg
            }
        }
    }

    override fun onInterrupt() {
        // No continuous monitoring state to tear down
    }

    override fun onDestroy() {
        if (instance === this) {
            instance = null
        }
        super.onDestroy()
    }

    fun goBack(): Boolean = performGlobalAction(GLOBAL_ACTION_BACK)

    fun scroll(direction: String): Boolean {
        if (isFinancialAppForeground()) return false
        val root = rootInActiveWindow ?: return false
        val action = if (direction == "up") {
            AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD
        } else {
            AccessibilityNodeInfo.ACTION_SCROLL_FORWARD
        }
        return findAndScroll(root, action)
    }

    fun clickByDescription(target: String): Boolean {
        if (isFinancialAppForeground()) return false
        val root = rootInActiveWindow ?: return false
        val lowered = target.lowercase()
        return findAndClick(root, lowered)
    }

    private fun isFinancialAppForeground(): Boolean {
        val pkg = currentForegroundPackage?.lowercase() ?: return false
        return pkg in FINANCIAL_BLOCKED_PACKAGES
    }

    private fun findAndScroll(node: AccessibilityNodeInfo?, action: Int): Boolean {
        if (node == null) return false
        if (node.isScrollable && node.performAction(action)) return true
        for (i in 0 until node.childCount) {
            if (findAndScroll(node.getChild(i), action)) return true
        }
        return false
    }

    private fun findAndClick(node: AccessibilityNodeInfo?, loweredTarget: String): Boolean {
        if (node == null) return false
        // Never interact with password fields
        if (node.isPassword) return false
        val textMatch = node.text?.toString()?.lowercase()?.contains(loweredTarget) == true
        val descMatch = node.contentDescription?.toString()?.lowercase()?.contains(loweredTarget) == true
        if ((textMatch || descMatch) && node.isClickable) {
            return node.performAction(AccessibilityNodeInfo.ACTION_CLICK)
        }
        for (i in 0 until node.childCount) {
            if (findAndClick(node.getChild(i), loweredTarget)) return true
        }
        return false
    }

    companion object {
        @Volatile
        var instance: SakhieAccessibilityService? = null
            private set

        @Volatile
        var currentForegroundPackage: String? = null
            private set

        val FINANCIAL_BLOCKED_PACKAGES = setOf(
            "com.phonepe.app",
            "com.google.android.apps.nbu.paisa.user",
            "net.one97.paytm",
            "in.org.npci.upiapp",
        )
    }
}
