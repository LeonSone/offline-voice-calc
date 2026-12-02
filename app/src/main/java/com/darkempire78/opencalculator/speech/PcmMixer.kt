package com.darkempire78.opencalculator.speech

/**
 * 把多段 16 kHz / 16-bit / mono PCM 拼成一条连续流。
 * 相邻片段重叠 15ms 做线性交叉淡化，避免拼接点的能量跳变造成“咔哒”声。
 *
 * 算法：每段先与已输出音频的尾部重叠；重叠区就地混合，再把剩余样本追加。
 * 输出长度 = 各段长度之和 - 每个接缝的重叠长度。
 */
object PcmMixer {

    const val DEFAULT_FADE_SAMPLES = 240 // 15ms @ 16kHz

    fun crossfade(clips: List<ShortArray>, fadeSamples: Int = DEFAULT_FADE_SAMPLES): ShortArray {
        if (clips.isEmpty()) return ShortArray(0)
        val nonEmpty = clips.filter { it.isNotEmpty() }
        if (nonEmpty.isEmpty()) return ShortArray(0)
        if (nonEmpty.size == 1) return nonEmpty[0].copyOf()

        val fade = fadeSamples.coerceAtLeast(0)
        val out = ShortArray(nonEmpty.sumOf { it.size })
        var outSize = 0

        for (clip in nonEmpty) {
            if (outSize == 0) {
                clip.copyInto(out, 0, 0, clip.size)
                outSize = clip.size
                continue
            }

            val overlap = minOf(fade, outSize, clip.size)
            if (overlap > 0) {
                val denominator = if (overlap > 1) overlap - 1 else 1
                val base = outSize - overlap
                for (i in 0 until overlap) {
                    val a = out[base + i].toInt()
                    val b = clip[i].toInt()
                    val mixed = if (overlap == 1) {
                        b
                    } else {
                        (a * (denominator - i) + b * i) / denominator
                    }
                    out[base + i] = mixed.toShort()
                }
            }

            val rest = clip.size - overlap
            clip.copyInto(out, outSize, overlap, clip.size)
            outSize += rest
        }

        return out.copyOf(outSize)
    }
}
