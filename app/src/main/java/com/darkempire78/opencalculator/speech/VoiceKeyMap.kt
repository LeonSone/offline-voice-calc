package com.darkempire78.opencalculator.speech

import com.darkempire78.opencalculator.R

/**
 * view.id 主表 + value 覆盖。
 * 未知 id（历史记录用的 decorView）返回空列表，只振动、不发声。
 */
object VoiceKeyMap {

    fun tokensFor(viewId: Int, value: String? = null): List<String> {
        return when (viewId) {
            R.id.zeroButton -> when (value) {
                "00" -> listOf("d0", "d0")
                "000" -> listOf("d0", "d0", "d0")
                else -> listOf("d0")
            }
            R.id.oneButton -> listOf("d1")
            R.id.twoButton -> listOf("d2")
            R.id.threeButton -> listOf("d3")
            R.id.fourButton -> listOf("d4")
            R.id.fiveButton -> listOf("d5")
            R.id.sixButton -> listOf("d6")
            R.id.sevenButton -> listOf("d7")
            R.id.eightButton -> listOf("d8")
            R.id.nineButton -> listOf("d9")

            R.id.pointButton -> listOf("dot")
            R.id.addButton -> listOf("add")
            R.id.subtractButton -> listOf("sub")
            R.id.multiplyButton -> listOf("mul")
            R.id.divideButton -> listOf("div")
            R.id.divideBy100Button -> listOf("percent")

            R.id.leftParenthesisButton -> listOf("lparen")
            R.id.rightParenthesisButton -> listOf("rparen")
            R.id.parenthesesButton -> if (value == ")") listOf("rparen") else listOf("lparen")

            R.id.clearButton -> listOf("clr")
            R.id.backspaceButton -> listOf("del")

            else -> emptyList()
        }
    }
}
