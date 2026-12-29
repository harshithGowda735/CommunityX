package com.sakhie.mother.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

object SakhiePalette {
    val Ivory = Color(0xFFFBF8F1)
    val SurfaceWarm = Color(0xFFFFFDF8)
    val BorderWarm = Color(0xFFE4DCCB)
    val Botanical = Color(0xFF315746)
    val BotanicalDark = Color(0xFF234033)
    val BotanicalSoft = Color(0xFFE8EFE9)
    val Honey = Color(0xFFE9BB73)
    val HoneyText = Color(0xFF9C6626)
    val HoneySoft = Color(0xFFFBF0DA)
    val Ink = Color(0xFF27372F)
    val Muted = Color(0xFF606C63)
    val AlertRed = Color(0xFF9C2F24)
    val AlertSoft = Color(0xFFFBE9E7)
}

private val LightColors = lightColorScheme(
    primary = SakhiePalette.Botanical,
    onPrimary = Color.White,
    primaryContainer = SakhiePalette.BotanicalSoft,
    onPrimaryContainer = SakhiePalette.Ink,
    secondary = SakhiePalette.Honey,
    onSecondary = SakhiePalette.BotanicalDark,
    secondaryContainer = SakhiePalette.HoneySoft,
    onSecondaryContainer = SakhiePalette.HoneyText,
    background = SakhiePalette.Ivory,
    onBackground = SakhiePalette.Ink,
    surface = SakhiePalette.SurfaceWarm,
    onSurface = SakhiePalette.Ink,
    outline = SakhiePalette.BorderWarm,
    error = SakhiePalette.AlertRed,
    onError = Color.White,
)

private val SakhieTypography = Typography(
    headlineLarge = TextStyle(fontSize = 30.sp, lineHeight = 36.sp, fontWeight = FontWeight.SemiBold, color = SakhiePalette.Ink),
    headlineMedium = TextStyle(fontSize = 24.sp, lineHeight = 30.sp, fontWeight = FontWeight.SemiBold, color = SakhiePalette.Ink),
    titleLarge = TextStyle(fontSize = 20.sp, lineHeight = 26.sp, fontWeight = FontWeight.SemiBold, color = SakhiePalette.Ink),
    bodyLarge = TextStyle(fontSize = 18.sp, lineHeight = 25.sp, color = SakhiePalette.Ink),
    bodyMedium = TextStyle(fontSize = 16.sp, lineHeight = 22.sp, color = SakhiePalette.Muted),
    labelLarge = TextStyle(fontSize = 16.sp, lineHeight = 20.sp, fontWeight = FontWeight.SemiBold),
)

@Composable
fun SakhieTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = LightColors,
        typography = SakhieTypography,
        content = content,
    )
}
