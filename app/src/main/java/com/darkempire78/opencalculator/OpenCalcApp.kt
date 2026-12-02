package com.darkempire78.opencalculator

import android.app.Application
import androidx.appcompat.app.AppCompatDelegate.*
import com.darkempire78.opencalculator.speech.VoicePack

class OpenCalcApp : Application() {

    override fun onCreate() {
        super.onCreate()

        VoicePack.preload(this, MyPreferences(this).voiceTimbre)

        // if the theme is overriding the system, the first creation doesn't work properly
        val forceDayNight = MyPreferences(this).forceDayNight
        if (forceDayNight != MODE_NIGHT_UNSPECIFIED && forceDayNight != MODE_NIGHT_FOLLOW_SYSTEM)
            setDefaultNightMode(forceDayNight)
    }
}