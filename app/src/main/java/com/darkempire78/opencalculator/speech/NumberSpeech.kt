package com.darkempire78.opencalculator.speech

/**
 * 纯 JVM 的读数逻辑：只消费格式化后的结果字符串，不参与求值。
 *
 * 规则：
 * - 先剔分组分隔符，再把实际小数分隔符统一成 '.'
 * - 整数按中文自然数读：15 -> 十五，1234 -> 一千二百三十四
 * - 小数位仍逐位读：3.14 -> 三点一四
 * - 整数位 > 15 位，或科学计数法正指数 >= 15，读 long
 * - 科学计数法指数也按自然数读
 */
object NumberSpeech {

    fun tokens(
        formatted: String,
        decimalSeparator: String,
        groupingSeparator: String
    ): List<String> {
        var text = formatted.trim()
        if (text.isEmpty()) return emptyList()

        if (groupingSeparator.isNotEmpty()) {
            text = text.replace(groupingSeparator, "")
        }
        if (decimalSeparator.isNotEmpty() && decimalSeparator != ".") {
            text = text.replace(decimalSeparator, ".")
        }

        val negative = text.startsWith("-")
        if (negative) text = text.substring(1)
        if (text.startsWith("+")) text = text.substring(1)

        val eIndex = text.indexOfFirst { it == 'E' || it == 'e' }
        if (eIndex >= 0) {
            val mantissa = text.substring(0, eIndex)
            val exponentRaw = text.substring(eIndex + 1).trim()
            val exponentNegative = exponentRaw.startsWith("-")
            val exponentDigits = exponentRaw.removePrefix("+").removePrefix("-")
            val exponent = exponentDigits.toIntOrNull()

            if (!exponentNegative && exponent != null && exponent >= 15) {
                return listOf("long")
            }

            val out = mutableListOf<String>()
            if (negative) out.add("neg")
            out.addAll(numberTokens(mantissa))
            out.add("pow10")
            if (exponentNegative) out.add("neg")
            out.addAll(exponentTokens(exponentDigits))
            out.add("pow")
            return out
        }

        val integerDigits = text.substringBefore(".").count { it.isDigit() }
        if (integerDigits > 15) return listOf("long")

        val out = mutableListOf<String>()
        if (negative) out.add("neg")
        out.addAll(numberTokens(text))
        return out
    }

    private fun numberTokens(text: String): List<String> {
        val out = mutableListOf<String>()
        val dot = text.indexOf('.')
        val intPart = if (dot >= 0) text.substring(0, dot) else text
        val fraction = if (dot >= 0) text.substring(dot + 1) else ""

        if (intPart.any { it.isDigit() }) {
            out.addAll(integerTokens(intPart))
        }
        if (dot >= 0) {
            out.add("dot")
            for (ch in fraction) {
                if (ch.isDigit()) out.add("d${ch - '0'}")
            }
        }
        return out
    }

    /** 0..999999999999999 的中文读法；调用方已保证长度。 */
    private fun integerTokens(raw: String): List<String> {
        val digits = raw.filter { it.isDigit() }
        if (digits.isEmpty()) return emptyList()
        val trimmed = digits.trimStart('0')
        if (trimmed.isEmpty()) return listOf("d0")

        val groups = mutableListOf<Int>()
        var end = trimmed.length
        while (end > 0) {
            val start = maxOf(0, end - 4)
            groups.add(0, trimmed.substring(start, end).toInt())
            end = start
        }

        val out = mutableListOf<String>()
        var pendingZero = false
        for (i in groups.indices) {
            val value = groups[i]
            val position = groups.size - 1 - i
            if (value == 0) {
                if (out.isNotEmpty()) pendingZero = true
                continue
            }
            if (out.isNotEmpty() && (pendingZero || value < 1000)) {
                if (out.last() != "d0") out.add("d0")
            }
            pendingZero = false
            out.addAll(groupTokens(value, bareTen = i == 0))
            when (position) {
                1 -> out.add("wan")
                2 -> out.add("yi")
                3 -> out.add("wanyi")
            }
        }
        return out
    }

    /**
     * 1..9999 的一组。
     * [bareTen] 仅在最高组为真：10 读“十”，而不是“一十”；
     * 低位组 10 要读“一十”（如 10010 -> 一万零一十）。
     */
    private fun groupTokens(n: Int, bareTen: Boolean): List<String> {
        val out = mutableListOf<String>()
        val thousands = n / 1000
        val hundreds = (n / 100) % 10
        val tens = (n / 10) % 10
        val ones = n % 10
        var zeroPending = false

        if (thousands > 0) {
            out.add("d$thousands")
            out.add("qian")
            if (hundreds == 0 && (tens > 0 || ones > 0)) zeroPending = true
        }
        if (hundreds > 0) {
            if (zeroPending && out.isNotEmpty() && out.last() != "d0") out.add("d0")
            zeroPending = false
            out.add("d$hundreds")
            out.add("bai")
            if (tens == 0 && ones > 0) zeroPending = true
        } else if (thousands > 0 && (tens > 0 || ones > 0)) {
            zeroPending = true
        }

        if (tens > 0) {
            if (zeroPending && out.isNotEmpty() && out.last() != "d0") out.add("d0")
            if (tens == 1 && bareTen && out.isEmpty()) {
                out.add("ten")
            } else {
                out.add("d$tens")
                out.add("ten")
            }
            if (ones > 0) out.add("d$ones")
        } else if (ones > 0) {
            if (zeroPending && out.isNotEmpty() && out.last() != "d0") out.add("d0")
            out.add("d$ones")
        }
        return out
    }

    private fun exponentTokens(digits: String): List<String> {
        if (digits.isEmpty()) return emptyList()
        return integerTokens(digits)
    }
}
