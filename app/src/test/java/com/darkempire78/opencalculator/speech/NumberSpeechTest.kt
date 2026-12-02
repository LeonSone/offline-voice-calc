package com.darkempire78.opencalculator.speech

import org.junit.Assert.assertEquals
import org.junit.Test

class NumberSpeechTest {

    @Test
    fun integerReadsNaturally() {
        assertEquals(
            listOf("d1", "qian", "d2", "bai", "d3", "ten", "d4"),
            tokens("1234")
        )
    }

    @Test
    fun fifteenReadsAsTenFive() {
        assertEquals(listOf("ten", "d5"), tokens("15"))
    }

    @Test
    fun twentyReadsAsTwoTen() {
        assertEquals(listOf("d2", "ten"), tokens("20"))
    }

    @Test
    fun zeroHundredOneKeepsZero() {
        assertEquals(listOf("d1", "bai", "d0", "d1"), tokens("101"))
    }

    @Test
    fun thousandTenKeepsZero() {
        assertEquals(listOf("d1", "qian", "d0", "d1", "ten"), tokens("1010"))
    }

    @Test
    fun tenThousand() {
        assertEquals(listOf("d1", "wan"), tokens("10000"))
    }

    @Test
    fun tenThousandOneKeepsZero() {
        assertEquals(listOf("d1", "wan", "d0", "d1"), tokens("10001"))
    }

    @Test
    fun tenThousandTenReadsOneTen() {
        assertEquals(listOf("d1", "wan", "d0", "d1", "ten"), tokens("10010"))
    }

    @Test
    fun oneHundredThousandReadsTenWan() {
        assertEquals(listOf("ten", "wan"), tokens("100000"))
    }

    @Test
    fun oneHundredMillionOneKeepsZero() {
        assertEquals(listOf("d1", "yi", "d0", "d1"), tokens("100000001"))
    }

    @Test
    fun oneHundredMillionOneThousandKeepsZero() {
        assertEquals(listOf("d1", "yi", "d0", "d1", "qian"), tokens("100001000"))
    }

    @Test
    fun oneTrillionReadsWanYi() {
        assertEquals(listOf("d1", "wanyi"), tokens("1000000000000"))
    }

    @Test
    fun fifteenDigitIntegerIsReadable() {
        assertEquals(listOf("d1", "bai", "wanyi"), tokens("100000000000000"))
    }

    @Test
    fun nineThousandNineHundredNinetyNine() {
        assertEquals(
            listOf("d9", "qian", "d9", "bai", "d9", "ten", "d9"),
            tokens("9999")
        )
    }

    @Test
    fun decimalPointReadsFractionDigitByDigit() {
        assertEquals(listOf("d3", "dot", "d1", "d4"), tokens("3.14"))
    }

    @Test
    fun zeroDecimalKeepsLeadingZero() {
        assertEquals(listOf("d0", "dot", "d0", "d5"), tokens("0.05"))
    }

    @Test
    fun negative() {
        assertEquals(listOf("neg", "d7"), tokens("-7"))
    }

    @Test
    fun zero() {
        assertEquals(listOf("d0"), tokens("0"))
    }

    @Test
    fun groupingSeparatorIsRemoved() {
        assertEquals(
            listOf("d1", "qian", "d2", "bai", "d3", "ten", "d4", "dot", "d5"),
            tokens("1,234.5", decimal = ".", grouping = ",")
        )
    }

    @Test
    fun decimalCommaAndGroupingDot() {
        assertEquals(
            listOf("d1", "qian", "d2", "bai", "d3", "ten", "d4", "dot", "d5"),
            tokens("1.234,5", decimal = ",", grouping = ".")
        )
    }

    @Test
    fun scientificPositiveExponent() {
        assertEquals(
            listOf("d1", "dot", "d2", "pow10", "ten", "pow"),
            tokens("1.2E+10")
        )
    }

    @Test
    fun scientificNegativeExponent() {
        assertEquals(
            listOf("d1", "dot", "d2", "pow10", "neg", "ten", "pow"),
            tokens("1.2E-10")
        )
    }

    @Test
    fun scientificSmallExponent() {
        assertEquals(
            listOf("d1", "pow10", "d4", "pow"),
            tokens("1E+4")
        )
    }

    @Test
    fun scientificPositiveExponentTwentyFiveIsLong() {
        assertEquals(listOf("long"), tokens("1.2E+25"))
    }

    @Test
    fun scientificNegativeExponentTwentyFiveIsRead() {
        assertEquals(
            listOf("d1", "dot", "d2", "pow10", "neg", "d2", "ten", "d5", "pow"),
            tokens("1.2E-25")
        )
    }

    @Test
    fun scientificPositiveExponentFifteenIsLong() {
        assertEquals(listOf("long"), tokens("1.2E+15"))
    }

    @Test
    fun scientificExponentTwelveReadsTwelve() {
        assertEquals(
            listOf("d1", "dot", "d2", "pow10", "ten", "d2", "pow"),
            tokens("1.2E+12")
        )
    }

    @Test
    fun scientificExponentFourteenIsNotLong() {
        assertEquals(
            listOf("d1", "dot", "d2", "pow10", "ten", "d4", "pow"),
            tokens("1.2E+14")
        )
    }

    @Test
    fun scientificLargeResultIsLong() {
        assertEquals(listOf("long"), tokens("1.2345E+19"))
    }

    @Test
    fun scientificHugeResultIsLong() {
        assertEquals(listOf("long"), tokens("1E+100"))
    }

    @Test
    fun sixteenDigitIntegerIsLong() {
        assertEquals(listOf("long"), tokens("1234567890123456"))
    }

    @Test
    fun indianGroupingIsRemoved() {
        assertEquals(
            listOf("ten", "d2", "wan", "d3", "qian", "d4", "bai", "d5", "ten", "d6"),
            tokens("1,23,456", decimal = ".", grouping = ",")
        )
    }

    @Test
    fun emptyResultHasNoTokens() {
        assertEquals(emptyList<String>(), tokens(""))
    }

    private fun tokens(
        formatted: String,
        decimal: String = ".",
        grouping: String = ","
    ): List<String> = NumberSpeech.tokens(formatted, decimal, grouping)
}
