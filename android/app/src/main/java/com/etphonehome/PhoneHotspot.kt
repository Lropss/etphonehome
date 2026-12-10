package com.etphonehome

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.TetheringManager
import android.os.Build
import android.provider.Settings
import android.view.View
import android.widget.Toast
import androidx.annotation.RequiresApi

internal object PhoneHotspot {
    fun settings(activity: Activity) {
        for (action in listOf("android.settings.TETHER_SETTINGS", Settings.ACTION_WIRELESS_SETTINGS, Settings.ACTION_SETTINGS)) {
            try {
                activity.startActivity(Intent(action))
                return
            } catch (_: ActivityNotFoundException) {
                continue
            } catch (_: SecurityException) {
                continue
            }
        }
        Toast.makeText(activity, R.string.phone_hotspot_manual, Toast.LENGTH_LONG).show()
    }

    fun start(activity: Activity, button: View) {
        if (Build.VERSION.SDK_INT < 36) {
            settings(activity)
            return
        }
        startNative(activity, button)
    }

    @RequiresApi(36)
    private fun startNative(activity: Activity, button: View) {
        val manager = activity.getSystemService(TetheringManager::class.java)
        if (manager == null) {
            settings(activity)
            return
        }
        button.isEnabled = false
        fun manual() {
            button.isEnabled = true
            if (activity.isFinishing || activity.isDestroyed) return
            Toast.makeText(activity, R.string.phone_hotspot_manual, Toast.LENGTH_LONG).show()
            settings(activity)
        }
        val request = TetheringManager.TetheringRequest.Builder(TetheringManager.TETHERING_WIFI).build()
        try {
            manager.startTethering(request, activity.mainExecutor, object : TetheringManager.StartTetheringCallback {
                override fun onTetheringStarted() {
                    button.isEnabled = true
                    if (!activity.isDestroyed && !activity.isFinishing) {
                        Toast.makeText(activity, R.string.phone_hotspot_started, Toast.LENGTH_LONG).show()
                    }
                }

                override fun onTetheringFailed(error: Int) = manual()
            })
        } catch (_: SecurityException) {
            manual()
        } catch (_: UnsupportedOperationException) {
            manual()
        }
    }
}
