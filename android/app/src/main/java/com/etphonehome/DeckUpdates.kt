package com.etphonehome

import android.content.Intent
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.os.Build
import android.widget.Button
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.core.content.FileProvider
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import java.io.File
import java.io.InputStream
import java.net.URL
import java.security.MessageDigest
import javax.net.ssl.HttpsURLConnection

class UpdateFileProvider : FileProvider()

internal class DeckUpdates(private val activity: MainActivity, private val button: Button) {
    private val prefs = activity.getSharedPreferences("deck_updates", 0)

    fun check(manual: Boolean) {
        val now = System.currentTimeMillis()
        if (!manual && now - prefs.getLong("last_check", 0) in 0 until 6 * 60 * 60 * 1000L) return
        prefs.edit().putLong("last_check", now).apply()
        runUpdateTask(R.string.deck_update_failed, manual) {
            val update = withContext(Dispatchers.IO) { findUpdate() }
            if (update != null && !activity.isFinishing && !activity.isDestroyed) {
                AlertDialog.Builder(activity)
                    .setMessage(activity.getString(R.string.deck_update_available, update.version))
                    .setNegativeButton(android.R.string.cancel, null)
                    .setPositiveButton(R.string.deck_update_install) { _, _ -> install(update) }
                    .show()
            } else if (manual && update == null) {
                show(R.string.deck_update_current)
            }
        }
    }

    private fun install(update: Update) {
        runUpdateTask(R.string.deck_update_download_failed, true) {
            val apk = withContext(Dispatchers.IO) { downloadAndVerify(update) }
            val uri = FileProvider.getUriForFile(activity, "${activity.packageName}.updates", apk)
            activity.startActivity(Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "application/vnd.android.package-archive")
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            })
        }
    }

    private fun runUpdateTask(errorText: Int, reportError: Boolean, operation: suspend () -> Unit) {
        if (!button.isEnabled) return
        button.isEnabled = false
        activity.lifecycleScope.launch {
            try {
                operation()
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                android.util.Log.w("DeckUpdates", "Update failed", error)
                if (reportError) show(errorText)
            } finally {
                button.isEnabled = true
            }
        }
    }

    private fun show(text: Int) {
        Toast.makeText(activity, text, Toast.LENGTH_SHORT).show()
    }

    private fun findUpdate(): Update? {
        val installed = versionKey(BuildConfig.VERSION_NAME) ?: return null
        val releases = http(API) { stream ->
            val bytes = java.io.ByteArrayOutputStream()
            val buffer = ByteArray(8192)
            while (true) {
                val count = stream.read(buffer)
                if (count < 0) break
                require(bytes.size() + count <= 2_000_000)
                bytes.write(buffer, 0, count)
            }
            JSONArray(bytes.toString("UTF-8"))
        }
        return (0 until releases.length()).mapNotNull { index ->
            val release = releases.getJSONObject(index)
            if (release.optBoolean("draft")) return@mapNotNull null
            val tag = release.getString("tag_name")
            if (!tag.startsWith("deck-link-v")) return@mapNotNull null
            val version = tag.removePrefix("deck-link-v")
            val key = versionKey(version) ?: return@mapNotNull null
            if (key <= installed) return@mapNotNull null
            val url = "https://github.com/$REPO/releases/download/$tag/Deck-Link-$version-Android.apk"
            val assets = release.getJSONArray("assets")
            (0 until assets.length()).firstNotNullOfOrNull { assetIndex ->
                val asset = assets.getJSONObject(assetIndex)
                val digest = asset.optString("digest")
                if (asset.optString("browser_download_url") == url && SHA256.matches(digest)) {
                    Update(version, key, url, digest.removePrefix("sha256:"))
                } else {
                    null
                }
            }
        }.maxByOrNull { it.key }
    }

    @Suppress("DEPRECATION")
    private fun downloadAndVerify(update: Update): File {
        val directory = File(activity.cacheDir, "deck-updates")
        directory.mkdirs()
        val temporary = File.createTempFile("download-", ".apk", directory)
        try {
            val digest = MessageDigest.getInstance("SHA-256")
            http(update.url) { stream ->
                temporary.outputStream().use { output ->
                    val buffer = ByteArray(8192)
                    var total = 0
                    while (true) {
                        val count = stream.read(buffer)
                        if (count < 0) break
                        total += count
                        require(total <= 80 * 1024 * 1024)
                        output.write(buffer, 0, count)
                        digest.update(buffer, 0, count)
                    }
                }
            }
            require(digest.digest().joinToString("") { "%02x".format(it) } == update.digest)

            val packages = activity.packageManager
            val flags = if (Build.VERSION.SDK_INT >= 28) {
                PackageManager.GET_SIGNING_CERTIFICATES
            } else {
                PackageManager.GET_SIGNATURES
            }
            val apk = requireNotNull(packages.getPackageArchiveInfo(temporary.path, flags))
            val installed = packages.getPackageInfo(activity.packageName, flags)
            require(apk.packageName == installed.packageName && versionCode(apk) > versionCode(installed))
            require(apk.versionName == update.version)
            require(signatures(installed).isNotEmpty() && signatures(apk) == signatures(installed))

            val target = File(directory, "Deck-Link.apk")
            require(temporary.renameTo(target))
            return target
        } finally {
            temporary.delete()
        }
    }

    @Suppress("DEPRECATION")
    private fun signatures(info: PackageInfo) = if (Build.VERSION.SDK_INT >= 28) {
        info.signingInfo?.apkContentsSigners?.toSet().orEmpty()
    } else {
        info.signatures?.toSet().orEmpty()
    }

    @Suppress("DEPRECATION")
    private fun versionCode(info: PackageInfo): Long = if (Build.VERSION.SDK_INT >= 28) {
        info.longVersionCode
    } else {
        info.versionCode.toLong()
    }

    private fun <T> http(url: String, read: (InputStream) -> T): T {
        val connection = URL(url).openConnection() as HttpsURLConnection
        try {
            connection.connectTimeout = 5000
            connection.readTimeout = 10000
            connection.setRequestProperty("User-Agent", "Deck-Link/" + BuildConfig.VERSION_NAME)
            return connection.inputStream.use(read)
        } finally {
            connection.disconnect()
        }
    }

    private data class Update(val version: String, val key: Version, val url: String, val digest: String)

    private data class Version(val major: Int, val minor: Int, val patch: Int, val stage: Int, val sequence: Int) :
        Comparable<Version> {
        override fun compareTo(other: Version) =
            compareValuesBy(this, other, Version::major, Version::minor, Version::patch, Version::stage, Version::sequence)
    }

    private fun versionKey(name: String): Version? {
        val match = VERSION.matchEntire(name) ?: return null
        val (major, minor, patch, stage, sequence) = match.destructured
        return Version(major.toInt(), minor.toInt(), patch.toInt(), STAGES.indexOf(stage), sequence.toIntOrNull() ?: 0)
    }

    companion object {
        private const val REPO = "Lropss/etphonehome"
        private const val API = "https://api.github.com/repos/$REPO/releases?per_page=50"
        private val VERSION = Regex("""(\d{1,8})\.(\d{1,8})\.(\d{1,8})(?:-(alpha|beta|rc)\.(\d{1,8}))?""")
        private val SHA256 = Regex("sha256:[0-9a-f]{64}")
        private val STAGES = listOf("alpha", "beta", "rc", "")
    }
}
