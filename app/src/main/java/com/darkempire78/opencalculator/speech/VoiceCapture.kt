package com.darkempire78.opencalculator.speech

import android.content.Context
import com.darkempire78.opencalculator.BuildConfig
import java.io.File

/**
 * Debug 旁路：把本次送入 AudioTrack 的 PCM 覆盖写到 filesDir/voice_capture/last.pcm。
 * release 下 BuildConfig.DEBUG=false，永远不落盘。
 */
class VoiceCapture(context: Context) {

    private val file = File(File(context.filesDir, "voice_capture"), "last.pcm")
    private var buffer: ShortArray? = null
    private var size = 0

    fun begin() {
        if (!BuildConfig.DEBUG) return
        buffer = ShortArray(MAX_SAMPLES)
        size = 0
    }

    fun append(data: ShortArray, offset: Int, count: Int) {
        if (!BuildConfig.DEBUG) return
        val buf = buffer ?: return
        val copyCount = minOf(count, buf.size - size)
        if (copyCount <= 0) return
        System.arraycopy(data, offset, buf, size, copyCount)
        size += copyCount
    }

    fun finish() {
        if (!BuildConfig.DEBUG) return
        val buf = buffer ?: return
        try {
            file.parentFile?.mkdirs()
            val bytes = ByteArray(size * 2)
            for (i in 0 until size) {
                val v = buf[i].toInt()
                bytes[2 * i] = (v and 0xFF).toByte()
                bytes[2 * i + 1] = ((v shr 8) and 0xFF).toByte()
            }
            file.writeBytes(bytes)
        } catch (_: Exception) {
            // 抓包失败不影响播放
        } finally {
            buffer = null
            size = 0
        }
    }

    fun cancel() {
        buffer = null
        size = 0
    }

    fun clear() {
        buffer = null
        size = 0
        file.delete()
    }

    private companion object {
        const val MAX_SAMPLES = 16000 * 5
    }
}
