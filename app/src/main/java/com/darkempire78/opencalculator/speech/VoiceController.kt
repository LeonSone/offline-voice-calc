package com.darkempire78.opencalculator.speech

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.view.accessibility.AccessibilityManager
import android.widget.TextView
import com.darkempire78.opencalculator.MyPreferences
import java.text.DecimalFormatSymbols

/**
 * 播报入口。普通按键只走 onKey；等号成功走 onResult，错误走 onError。
 * TalkBack 开启时完全让位给系统朗读。
 */
class VoiceController(
    context: Context,
    private val resultDisplay: TextView
) {

    private val appContext = context.applicationContext
    private val preferences = MyPreferences(appContext)
    private val speaker = ClipSpeaker(appContext)
    private val mainHandler = Handler(Looper.getMainLooper())
    private val accessibilityManager =
        appContext.getSystemService(Context.ACCESSIBILITY_SERVICE) as? AccessibilityManager

    fun onKey(tokens: List<String>) {
        if (tokens.isEmpty() || isTalkBackEnabled()) return
        if (!preferences.voiceEnabled || !preferences.keyVoiceEnabled) return
        val clips = clipsFor(tokens, currentVoice())
        if (clips.isNotEmpty()) speaker.speak(clips, rateFactor())
    }

    fun onResult(formatted: String) {
        if (formatted.isEmpty()) return
        if (!preferences.voiceEnabled || !preferences.resultVoiceEnabled) return

        if (isTalkBackEnabled()) {
            mainHandler.post {
                resultDisplay.announceForAccessibility(formatted)
            }
            return
        }

        val symbols = DecimalFormatSymbols.getInstance()
        val tokens = NumberSpeech.tokens(
            formatted,
            symbols.decimalSeparator.toString(),
            symbols.groupingSeparator.toString()
        )
        if (tokens.isEmpty()) return
        val clips = mutableListOf<ShortArray>()
        VoicePack.get(appContext, currentVoice(), "eq")?.let { clips.add(it) }
        clips.addAll(clipsFor(tokens, currentVoice()))
        if (clips.isNotEmpty()) speaker.speak(clips, rateFactor())
    }

    fun onError() {
        if (!preferences.voiceEnabled || !preferences.resultVoiceEnabled) return

        if (isTalkBackEnabled()) {
            mainHandler.post {
                val text = resultDisplay.text?.toString().orEmpty()
                if (text.isNotEmpty()) resultDisplay.announceForAccessibility(text)
            }
            return
        }

        VoicePack.get(appContext, currentVoice(), "err")?.let {
            speaker.speak(listOf(it), rateFactor())
        }
    }

    fun stop() {
        speaker.stop()
    }

    fun release() {
        speaker.release()
    }

    private fun isTalkBackEnabled(): Boolean =
        accessibilityManager?.isTouchExplorationEnabled == true

    private fun currentVoice(): String =
        VoicePack.normalize(preferences.voiceTimbre)

    private fun rateFactor(): Float = when (preferences.voiceRate) {
        0 -> 0.85f
        2 -> 1.15f
        else -> 1.0f
    }

    private fun clipsFor(tokens: List<String>, voice: String): List<ShortArray> =
        tokens.mapNotNull { VoicePack.get(appContext, voice, it) }
}
