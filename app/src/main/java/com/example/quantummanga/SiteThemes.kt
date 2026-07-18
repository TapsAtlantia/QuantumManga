package com.example.quantummanga

import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.drawable.Drawable
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.LayerDrawable
import android.graphics.drawable.RippleDrawable

data class SiteTheme(
    val headerTop: String,
    val headerBottom: String,
    val primary: Int,
    val secondary: Int,
    val bg: Int,
    val cardStart: Int,
    val cardEnd: Int,
    val border: Int,
    val borderAccent: Int,
    val glow: Int,
    val text: Int,
    val textMuted: Int,
    val danger: Int,
    val corner: Float,
    val borderW: Float,
    val orient: GradientDrawable.Orientation,
    val pixelTheme: String,
    val glowColor: Int,
    val glowRadius: Float,
)

object Themes {

    var density: Float = 2f

    private fun dp(v: Float) = (v * density + 0.5f).toInt()
    private fun dpF(v: Float) = v * density
    fun alpha(color: Int, a: Int): Int = (color and 0x00FFFFFF) or (a shl 24)

    // ======================== THEME DEFINITIONS ========================

    val all = mapOf(
        // MANGAFIRE — Inferno: flame orange, ember glow, burnt wood borders
        "MangaFire" to SiteTheme(
            "MANGA", "FIRE",
            0xFFFF6B35.toInt(), 0xFFFFB347.toInt(),
            0xFF0E0804.toInt(),
            0xFF1C0F08.toInt(), 0xFF281812.toInt(),
            0xFF6B3410.toInt(), 0xFFFF6B35.toInt(),
            0xFFFF4500.toInt(),
            0xFFFFF0E0.toInt(), 0xFFBB9978.toInt(),
            0xFFFF4444.toInt(),
            10f, 2f,
            GradientDrawable.Orientation.TL_BR,
            "FIRE",
            0xFFFF6B35.toInt(), 4f,
        ),
        // MANGADEX — Abyss: deep ocean teal, bioluminescent glow, crystalline borders
        "MangaDex" to SiteTheme(
            "MANGA", "DEX",
            0xFF00BCD4.toInt(), 0xFF4DD0E1.toInt(),
            0xFF040D14.toInt(),
            0xFF0A1822.toInt(), 0xFF102030.toInt(),
            0xFF0D47A1.toInt(), 0xFF00BCD4.toInt(),
            0xFF00E5FF.toInt(),
            0xFFE0F7FA.toInt(), 0xFF6098B0.toInt(),
            0xFFFF6B6B.toInt(),
            16f, 1.5f,
            GradientDrawable.Orientation.TOP_BOTTOM,
            "OCEAN",
            0xFF00BCD4.toInt(), 3f,
        ),
        // NOVELUPDATES — Grimoire: old gold, leather, ancient book borders
        "NovelUpdates" to SiteTheme(
            "NOVEL", "UPDATES",
            0xFFC5A55A.toInt(), 0xFFD4AF37.toInt(),
            0xFF0C0A06.toInt(),
            0xFF1C1408.toInt(), 0xFF221A10.toInt(),
            0xFF7A6540.toInt(), 0xFFC5A55A.toInt(),
            0xFFFFD700.toInt(),
            0xFFF5E6C8.toInt(), 0xFFA08968.toInt(),
            0xFFCD5C5C.toInt(),
            8f, 2.5f,
            GradientDrawable.Orientation.BL_TR,
            "GRIMOIRE",
            0xFFC5A55A.toInt(), 3f,
        ),
        // NOVELOUS — Enchanted: amethyst crystal, prismatic glow, magical borders
        "Novelous" to SiteTheme(
            "NOVEL", "OUS",
            0xFFBA68C8.toInt(), 0xFFCE93D8.toInt(),
            0xFF0A0618.toInt(),
            0xFF160E24.toInt(), 0xFF1E1432.toInt(),
            0xFF6A1B9A.toInt(), 0xFFBA68C8.toInt(),
            0xFFE040FB.toInt(),
            0xFFF3E5F5.toInt(), 0xFF9575A8.toInt(),
            0xFFFF6090.toInt(),
            18f, 1.5f,
            GradientDrawable.Orientation.BR_TL,
            "ENCHANT",
            0xFFBA68C8.toInt(), 4f,
        ),
        // ROYALROAD — Crown: imperial gold, regal purple, gilded borders
        "RoyalRoad" to SiteTheme(
            "ROYAL", "ROAD",
            0xFFFFD700.toInt(), 0xFFFFC107.toInt(),
            0xFF0A0810.toInt(),
            0xFF141020.toInt(), 0xFF1C1630.toInt(),
            0xFFB8860B.toInt(), 0xFFFFD700.toInt(),
            0xFFFFD700.toInt(),
            0xFFFFF8E1.toInt(), 0xFFA89060.toInt(),
            0xFFFF5252.toInt(),
            6f, 3f,
            GradientDrawable.Orientation.LEFT_RIGHT,
            "CROWN",
            0xFFFFD700.toInt(), 4f,
        ),
        // HONEYFEED — Meadow: honey gold, forest green, organic vine borders
        "HoneyFeed" to SiteTheme(
            "HONEY", "FEED",
            0xFFF0A500.toInt(), 0xFF4CAF50.toInt(),
            0xFF080C08.toInt(),
            0xFF101810.toInt(), 0xFF182218.toInt(),
            0xFF2E7D32.toInt(), 0xFFF0A500.toInt(),
            0xFFFFB300.toInt(),
            0xFFE8F5E9.toInt(), 0xFF7DA57D.toInt(),
            0xFFFF6E40.toInt(),
            14f, 2f,
            GradientDrawable.Orientation.TL_BR,
            "MEADOW",
            0xFF4CAF50.toInt(), 3f,
        ),
        // ARCHIVE OF OUR OWN — Sanctum: dark crimson, gothic iron, angular borders
        "Archive of Our Own" to SiteTheme(
            "AO3", "ARCHIVE",
            0xFFC62828.toInt(), 0xFFBDBDBD.toInt(),
            0xFF0C0808.toInt(),
            0xFF1C1010.toInt(), 0xFF261616.toInt(),
            0xFF5A0A0A.toInt(), 0xFFC62828.toInt(),
            0xFFEF5350.toInt(),
            0xFFFFEBEE.toInt(), 0xFFA08080.toInt(),
            0xFFFF1744.toInt(),
            4f, 2.5f,
            GradientDrawable.Orientation.TOP_BOTTOM,
            "CYBER",
            0xFF00FF41.toInt(), 5f,
        ),
    )

    // ======================== DRAWABLE FACTORIES ========================

    /** Drawer background — deep gradient with subtle accent wash + edge border */
    fun drawerBg(t: SiteTheme): Drawable {
        val base = GradientDrawable(t.orient, intArrayOf(t.bg, t.cardStart))
        val wash = GradientDrawable(
            GradientDrawable.Orientation.TOP_BOTTOM,
            intArrayOf(alpha(t.primary, 0x08), Color.TRANSPARENT, alpha(t.secondary, 0x08))
        )
        val edge = GradientDrawable().apply {
            setColor(Color.TRANSPARENT)
            setStroke(dp(1f).coerceAtLeast(1), alpha(t.border, 0x50))
        }
        return LayerDrawable(arrayOf(base, wash, edge))
    }

    /**
     * Ornate card — 4-layer frame like a sci-fi/fantasy panel:
     * [outer glow] → [metallic gradient border] → [fill] → [inner accent line]
     */
    fun card(t: SiteTheme): Drawable {
        val r = dpF(t.corner)
        val bw = dp(t.borderW)

        val glow = GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            setColor(alpha(t.glow, 0x10))
            cornerRadius = r + dp(4f)
        }
        val border = GradientDrawable(t.orient, intArrayOf(
            t.border, t.borderAccent, t.border
        )).apply { cornerRadius = r + dp(1f) }

        val fill = GradientDrawable(t.orient, intArrayOf(
            t.cardStart, t.cardEnd
        )).apply { cornerRadius = r }

        val inner = GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            setStroke(dp(0.5f).coerceAtLeast(1), alpha(t.borderAccent, 0x18))
            setColor(Color.TRANSPARENT)
            cornerRadius = (r - dpF(3f)).coerceAtLeast(0f)
        }

        val g = dp(2f)
        val b = g + bw
        val i = b + dp(4f)

        return LayerDrawable(arrayOf(glow, border, fill, inner)).apply {
            setLayerInset(0, 0, 0, 0, 0)
            setLayerInset(1, g, g, g, g)
            setLayerInset(2, b, b, b, b)
            setLayerInset(3, i, i, i, i)
        }
    }

    /** Header frame — stronger glow, accent-tinted fill, prominent border */
    fun header(t: SiteTheme): Drawable {
        val r = dpF(t.corner)
        val bw = dp(t.borderW)

        val glow = GradientDrawable().apply {
            setColor(alpha(t.glow, 0x18))
            cornerRadius = r + dp(3f)
        }
        val border = GradientDrawable(t.orient, intArrayOf(
            t.borderAccent, t.border, t.borderAccent
        )).apply { cornerRadius = r + dp(1f) }

        val fill = GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT, intArrayOf(
            alpha(t.primary, 0x15), t.cardStart, alpha(t.secondary, 0x15)
        )).apply { cornerRadius = r }

        val inner = GradientDrawable().apply {
            setStroke(dp(0.5f).coerceAtLeast(1), alpha(t.primary, 0x25))
            setColor(Color.TRANSPARENT)
            cornerRadius = (r - dpF(3f)).coerceAtLeast(0f)
        }

        val g = dp(2f)
        val b = g + bw
        val i = b + dp(4f)

        return LayerDrawable(arrayOf(glow, border, fill, inner)).apply {
            setLayerInset(0, 0, 0, 0, 0)
            setLayerInset(1, g, g, g, g)
            setLayerInset(2, b, b, b, b)
            setLayerInset(3, i, i, i, i)
        }
    }

    /** Handle tab — gradient bar with glow shadow, flush right edge, rounded left */
    fun handle(t: SiteTheme): Drawable {
        val shadow = GradientDrawable().apply {
            setColor(alpha(t.glow, 0x35))
            cornerRadii = floatArrayOf(
                dpF(6f), dpF(6f), 0f, 0f, 0f, 0f, dpF(6f), dpF(6f)
            )
        }
        val bar = GradientDrawable(
            GradientDrawable.Orientation.TOP_BOTTOM,
            intArrayOf(t.primary, t.secondary)
        ).apply {
            cornerRadii = floatArrayOf(
                dpF(5f), dpF(5f), 0f, 0f, 0f, 0f, dpF(5f), dpF(5f)
            )
        }
        return LayerDrawable(arrayOf(shadow, bar)).apply {
            setLayerInset(0, dp(10f), 0, 0, 0)
            setLayerInset(1, dp(12f), dp(1f), 0, dp(1f))
        }
    }

    /** Ornamental divider — gradient that fades from edges to bright accent center */
    fun divider(t: SiteTheme): Drawable {
        return GradientDrawable(
            GradientDrawable.Orientation.LEFT_RIGHT,
            intArrayOf(
                Color.TRANSPARENT,
                alpha(t.borderAccent, 0x25),
                alpha(t.primary, 0x50),
                alpha(t.borderAccent, 0x25),
                Color.TRANSPARENT
            )
        )
    }

    /** Touch ripple — themed accent color, no persistent background */
    fun ripple(t: SiteTheme): Drawable {
        val mask = GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            setColor(Color.WHITE)
            cornerRadius = dpF(10f)
        }
        return RippleDrawable(
            ColorStateList.valueOf(alpha(t.primary, 0x20)),
            null, mask
        )
    }

    /** Close button — circular with danger color accent */
    fun closeBtn(t: SiteTheme): Drawable {
        val bg = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(alpha(t.danger, 0x15))
            setStroke(dp(1f).coerceAtLeast(1), alpha(t.danger, 0x40))
        }
        return RippleDrawable(
            ColorStateList.valueOf(alpha(t.danger, 0x30)),
            bg, null
        )
    }
}
