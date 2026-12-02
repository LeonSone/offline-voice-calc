package com.darkempire78.opencalculator.speech

import android.content.Context
import android.util.Log
import com.darkempire78.opencalculator.R

/**
 * Token -> res/raw 的固定常量表，按音色分组。
 *
 * 不要改成 getIdentifier：release 开了 shrinkResources，动态查名字会被裁掉。
 * 默认音色用 v_*；晓伊用 vy_*；云希用 vz_*。
 */
object VoicePack {

    const val DEFAULT_VOICE = "xiaoxiao"
    const val VOICE_XIAOXIAO = "xiaoxiao"
    const val VOICE_XIAOYI = "xiaoyi"
    const val VOICE_YUNXI = "yunxi"

    private val voices: Map<String, Map<String, Int>> = linkedMapOf(
        "xiaoxiao" to linkedMapOf(
            "d0" to R.raw.v_d0,
            "d1" to R.raw.v_d1,
            "d2" to R.raw.v_d2,
            "d3" to R.raw.v_d3,
            "d4" to R.raw.v_d4,
            "d5" to R.raw.v_d5,
            "d6" to R.raw.v_d6,
            "d7" to R.raw.v_d7,
            "d8" to R.raw.v_d8,
            "d9" to R.raw.v_d9,
            "dot" to R.raw.v_dot,
            "neg" to R.raw.v_neg,
            "ten" to R.raw.v_ten,
            "bai" to R.raw.v_bai,
            "qian" to R.raw.v_qian,
            "wan" to R.raw.v_wan,
            "yi" to R.raw.v_yi,
            "wanyi" to R.raw.v_wanyi,
            "pow10" to R.raw.v_pow10,
            "pow" to R.raw.v_pow,
            "add" to R.raw.v_add,
            "sub" to R.raw.v_sub,
            "mul" to R.raw.v_mul,
            "div" to R.raw.v_div,
            "percent" to R.raw.v_percent,
            "lparen" to R.raw.v_lparen,
            "rparen" to R.raw.v_rparen,
            "eq" to R.raw.v_eq,
            "clr" to R.raw.v_clr,
            "del" to R.raw.v_del,
            "err" to R.raw.v_err,
            "long" to R.raw.v_long
        ),
        "xiaoyi" to linkedMapOf(
            "d0" to R.raw.vy_d0,
            "d1" to R.raw.vy_d1,
            "d2" to R.raw.vy_d2,
            "d3" to R.raw.vy_d3,
            "d4" to R.raw.vy_d4,
            "d5" to R.raw.vy_d5,
            "d6" to R.raw.vy_d6,
            "d7" to R.raw.vy_d7,
            "d8" to R.raw.vy_d8,
            "d9" to R.raw.vy_d9,
            "dot" to R.raw.vy_dot,
            "neg" to R.raw.vy_neg,
            "ten" to R.raw.vy_ten,
            "bai" to R.raw.vy_bai,
            "qian" to R.raw.vy_qian,
            "wan" to R.raw.vy_wan,
            "yi" to R.raw.vy_yi,
            "wanyi" to R.raw.vy_wanyi,
            "pow10" to R.raw.vy_pow10,
            "pow" to R.raw.vy_pow,
            "add" to R.raw.vy_add,
            "sub" to R.raw.vy_sub,
            "mul" to R.raw.vy_mul,
            "div" to R.raw.vy_div,
            "percent" to R.raw.vy_percent,
            "lparen" to R.raw.vy_lparen,
            "rparen" to R.raw.vy_rparen,
            "eq" to R.raw.vy_eq,
            "clr" to R.raw.vy_clr,
            "del" to R.raw.vy_del,
            "err" to R.raw.vy_err,
            "long" to R.raw.vy_long
        ),
        "yunxi" to linkedMapOf(
            "d0" to R.raw.vz_d0,
            "d1" to R.raw.vz_d1,
            "d2" to R.raw.vz_d2,
            "d3" to R.raw.vz_d3,
            "d4" to R.raw.vz_d4,
            "d5" to R.raw.vz_d5,
            "d6" to R.raw.vz_d6,
            "d7" to R.raw.vz_d7,
            "d8" to R.raw.vz_d8,
            "d9" to R.raw.vz_d9,
            "dot" to R.raw.vz_dot,
            "neg" to R.raw.vz_neg,
            "ten" to R.raw.vz_ten,
            "bai" to R.raw.vz_bai,
            "qian" to R.raw.vz_qian,
            "wan" to R.raw.vz_wan,
            "yi" to R.raw.vz_yi,
            "wanyi" to R.raw.vz_wanyi,
            "pow10" to R.raw.vz_pow10,
            "pow" to R.raw.vz_pow,
            "add" to R.raw.vz_add,
            "sub" to R.raw.vz_sub,
            "mul" to R.raw.vz_mul,
            "div" to R.raw.vz_div,
            "percent" to R.raw.vz_percent,
            "lparen" to R.raw.vz_lparen,
            "rparen" to R.raw.vz_rparen,
            "eq" to R.raw.vz_eq,
            "clr" to R.raw.vz_clr,
            "del" to R.raw.vz_del,
            "err" to R.raw.vz_err,
            "long" to R.raw.vz_long
        ),
    )

    @Volatile
    private var cache: MutableMap<String, Map<String, ShortArray>> = HashMap()

    fun preload(context: Context, voice: String = DEFAULT_VOICE) {
        load(context, normalize(voice))
    }

    fun get(context: Context, voice: String, token: String): ShortArray? =
        load(context, normalize(voice))[token]

    fun tokenCount(voice: String): Int = voices[normalize(voice)]?.size ?: 0

    fun normalize(voice: String): String =
        if (voices.containsKey(voice)) voice else DEFAULT_VOICE

    private fun load(context: Context, voice: String): Map<String, ShortArray> {
        cache[voice]?.let { return it }
        synchronized(this) {
            cache[voice]?.let { return it }
            val resources = voices[voice] ?: voices[DEFAULT_VOICE]!!
            val loaded = LinkedHashMap<String, ShortArray>(resources.size)
            for ((token, resId) in resources) {
                try {
                    context.resources.openRawResource(resId).use { input ->
                        val bytes = input.readBytes()
                        if (bytes.size < 2) {
                            Log.w("VoicePack", "empty pcm: $voice/$token")
                            return@use
                        }
                        val shorts = ShortArray(bytes.size / 2)
                        for (i in shorts.indices) {
                            val lo = bytes[2 * i].toInt() and 0xFF
                            val hi = bytes[2 * i + 1].toInt() and 0xFF
                            shorts[i] = ((lo or (hi shl 8)).toShort())
                        }
                        loaded[token] = shorts
                    }
                } catch (e: Exception) {
                    Log.w("VoicePack", "missing token: $voice/$token", e)
                }
            }
            cache[voice] = loaded
            return loaded
        }
    }
}
