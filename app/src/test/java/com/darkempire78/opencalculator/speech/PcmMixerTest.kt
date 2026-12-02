package com.darkempire78.opencalculator.speech

import org.junit.Assert.assertEquals
import org.junit.Test

class PcmMixerTest {

    @Test
    fun singleClipIsCopied() {
        val clip = shortArrayOf(1, 2, 3)
        assertArrayEquals(clip, PcmMixer.crossfade(listOf(clip)))
    }

    @Test
    fun emptyInputProducesEmptyOutput() {
        assertEquals(0, PcmMixer.crossfade(emptyList()).size)
        assertEquals(0, PcmMixer.crossfade(listOf(ShortArray(0))).size)
    }

    @Test
    fun twoClipsOverlapAtBoundary() {
        val a = shortArrayOf(1, 2, 3, 4)
        val b = shortArrayOf(5, 6, 7, 8)
        val out = PcmMixer.crossfade(listOf(a, b), fadeSamples = 2)
        // 重叠区从 a 的尾部线性过渡到 b 的头部：首样本仍是 a，末样本已是 b。
        assertArrayEquals(shortArrayOf(1, 2, 3, 6, 7, 8), out)
    }

    @Test
    fun fadeIsClampedToShorterClip() {
        val a = shortArrayOf(1, 2)
        val b = shortArrayOf(3, 4)
        val out = PcmMixer.crossfade(listOf(a, b), fadeSamples = 240)
        assertArrayEquals(shortArrayOf(1, 4), out)
    }

    @Test
    fun threeClipsKeepMiddleClip() {
        val out = PcmMixer.crossfade(
            listOf(
                shortArrayOf(1, 2, 3, 4),
                shortArrayOf(5, 6, 7, 8),
                shortArrayOf(9, 10, 11, 12)
            ),
            fadeSamples = 2
        )
        assertArrayEquals(shortArrayOf(1, 2, 3, 6, 7, 10, 11, 12), out)
    }

    private fun assertArrayEquals(expected: ShortArray, actual: ShortArray) {
        assertEquals(expected.size, actual.size)
        for (i in expected.indices) {
            assertEquals("index $i", expected[i].toInt(), actual[i].toInt())
        }
    }
}
