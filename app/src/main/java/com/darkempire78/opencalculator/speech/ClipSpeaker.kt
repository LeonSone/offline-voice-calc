package com.darkempire78.opencalculator.speech

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioTrack
import android.media.PlaybackParams
import android.os.Build
import android.util.Log
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger
import kotlin.math.roundToInt

/**
 * 单 AudioTrack（MODE_STREAM）+ 单播放线程 + generation 打断。
 * 每个片段按 20ms 小块写入，连按新请求时最多残留一小块。
 */
class ClipSpeaker(context: Context) {

    private val appContext = context.applicationContext
    private val audioManager =
        appContext.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private val capture = VoiceCapture(appContext)

    private val generation = AtomicInteger(0)
    private val running = AtomicBoolean(true)
    private val queue = LinkedBlockingQueue<Request>(1)

    private val audioAttributes: AudioAttributes = AudioAttributes.Builder()
        .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
        .build()

    private var track: AudioTrack? = null
    private var hasFocus = false
    private var focusRequest: Any? = null

    private val focusListener = AudioManager.OnAudioFocusChangeListener { change ->
        if (change == AudioManager.AUDIOFOCUS_LOSS ||
            change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT
        ) {
            stopInternal()
        }
    }

    private val worker: Thread = Thread {
        while (running.get()) {
            val request = try {
                queue.poll(250, TimeUnit.MILLISECONDS)
            } catch (_: InterruptedException) {
                break
            } ?: continue

            if (!running.get() || request.generation != generation.get()) continue
            play(request)
        }
    }.apply {
        name = "VoiceClipSpeaker"
        isDaemon = true
        start()
    }

    fun speak(clips: List<ShortArray>, speed: Float = 1.0f) {
        if (clips.isEmpty() || !running.get()) return
        val requestGeneration = generation.incrementAndGet()
        queue.clear()
        queue.offer(Request(requestGeneration, clips, speed.coerceIn(0.5f, 1.5f)))
    }

    fun stop() {
        stopInternal()
        abandonFocus()
    }

    fun release() {
        running.set(false)
        queue.clear()
        worker.interrupt()
        try {
            worker.join(1000)
        } catch (_: InterruptedException) {
            Thread.currentThread().interrupt()
        }
        stopInternal()
        try {
            track?.release()
        } catch (_: Exception) {
        }
        track = null
        capture.clear()
    }

    private fun play(request: Request) {
        val track = ensureTrack() ?: return
        applySpeed(track, request.speed)
        requestFocus()
        capture.begin()

        try {
            if (track.playState != AudioTrack.PLAYSTATE_PLAYING) {
                track.play()
            }
        } catch (e: Exception) {
            Log.w("ClipSpeaker", "play failed", e)
            capture.cancel()
            return
        }

        for (clip in request.clips) {
            var offset = 0
            while (offset < clip.size) {
                if (!running.get() || request.generation != generation.get()) {
                    capture.cancel()
                    return
                }
                val count = minOf(CHUNK_SAMPLES, clip.size - offset)
                val written = try {
                    track.write(clip, offset, count)
                } catch (e: Exception) {
                    Log.w("ClipSpeaker", "write failed", e)
                    -1
                }
                if (written <= 0) {
                    capture.cancel()
                    return
                }
                capture.append(clip, offset, written)
                offset += written
            }
        }

        capture.finish()
    }

    private fun applySpeed(track: AudioTrack, speed: Float) {
        val clamped = speed.coerceIn(0.5f, 1.5f)
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                track.setPlaybackParams(
                    PlaybackParams()
                        .setSpeed(clamped)
                        .setPitch(1.0f)
                )
            } else {
                track.setPlaybackRate((SAMPLE_RATE * clamped).roundToInt())
            }
        } catch (e: Exception) {
            Log.w("ClipSpeaker", "setPlaybackParams failed: $clamped", e)
            try {
                track.setPlaybackRate((SAMPLE_RATE * clamped).roundToInt())
            } catch (fallback: Exception) {
                Log.w("ClipSpeaker", "setPlaybackRate failed: $clamped", fallback)
            }
        }
    }

    private fun ensureTrack(): AudioTrack? {
        track?.let {
            if (it.state == AudioTrack.STATE_INITIALIZED) return it
            it.release()
            track = null
        }

        val minBuffer = AudioTrack.getMinBufferSize(
            SAMPLE_RATE,
            AudioFormat.CHANNEL_OUT_MONO,
            AudioFormat.ENCODING_PCM_16BIT
        )
        if (minBuffer <= 0) return null
        val bufferSize = maxOf(minBuffer, 4096)

        val newTrack = try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                AudioTrack.Builder()
                    .setAudioAttributes(audioAttributes)
                    .setAudioFormat(
                        AudioFormat.Builder()
                            .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                            .setSampleRate(SAMPLE_RATE)
                            .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                            .build()
                    )
                    .setTransferMode(AudioTrack.MODE_STREAM)
                    .setBufferSizeInBytes(bufferSize)
                    .build()
            } else {
                @Suppress("DEPRECATION")
                AudioTrack(
                    AudioManager.STREAM_MUSIC,
                    SAMPLE_RATE,
                    AudioFormat.CHANNEL_OUT_MONO,
                    AudioFormat.ENCODING_PCM_16BIT,
                    bufferSize,
                    AudioTrack.MODE_STREAM
                )
            }
        } catch (e: Exception) {
            Log.w("ClipSpeaker", "AudioTrack init failed", e)
            null
        } ?: return null

        if (newTrack.state != AudioTrack.STATE_INITIALIZED) {
            newTrack.release()
            return null
        }
        track = newTrack
        return newTrack
    }

    private fun requestFocus(): Boolean {
        if (hasFocus) return true
        val granted = try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val request = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
                    .setAudioAttributes(audioAttributes)
                    .setOnAudioFocusChangeListener(focusListener)
                    .build()
                focusRequest = request
                audioManager.requestAudioFocus(request)
            } else {
                audioManager.requestAudioFocus(
                    focusListener,
                    AudioManager.STREAM_MUSIC,
                    AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK
                )
            }
        } catch (e: Exception) {
            Log.w("ClipSpeaker", "focus request failed", e)
            AudioManager.AUDIOFOCUS_REQUEST_FAILED
        }
        hasFocus = granted == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
        return hasFocus
    }

    private fun abandonFocus() {
        if (!hasFocus) return
        hasFocus = false
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                (focusRequest as? AudioFocusRequest)?.let {
                    audioManager.abandonAudioFocusRequest(it)
                }
            } else {
                audioManager.abandonAudioFocus(focusListener)
            }
        } catch (_: Exception) {
        }
        focusRequest = null
    }

    private fun stopInternal() {
        generation.incrementAndGet()
        queue.clear()
        capture.cancel()
        hasFocus = false
        try {
            track?.let {
                if (it.playState == AudioTrack.PLAYSTATE_PLAYING) it.pause()
                it.flush()
            }
        } catch (_: Exception) {
        }
    }

    private data class Request(
        val generation: Int,
        val clips: List<ShortArray>,
        val speed: Float
    )

    private companion object {
        const val SAMPLE_RATE = 16000
        const val CHUNK_SAMPLES = 320 // 20ms
    }
}
