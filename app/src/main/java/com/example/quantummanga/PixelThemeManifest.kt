package com.example.quantummanga

/**
 * ============================================================================
 *  PIXEL ART MANIFEST — this is YOUR control panel.
 * ============================================================================
 *  Every theme's art is plain PNG files in  res/drawable-nodpi/  that you can
 *  open and repaint in any pixel editor (Aseprite, Piskel, LibreSprite, even
 *  MS Paint). The engine only positions and animates them.
 *
 *  Coordinate system: positions are FRACTIONS of the drawer (0.0 - 1.0).
 *  fx = 0.5, fy = 0.0 means "horizontal middle of the drawer, at the top edge".
 *  Negative values push the sprite OUTSIDE the drawer (into the page).
 *
 *  Physics types:
 *   STATIC - never moves
 *   SWING  - hangs from its anchor and swings with spring physics when the
 *            drawer opens or the menu is scrolled (chains, lanterns, signs)
 *   BOB    - floats up/down gently on a sine wave (jellyfish, spirits)
 *   SWAY   - rotates gently around its anchor like wind (vines, plants)
 *   PATH   - travels horizontally, wrapping around (fish, bees, birds)
 *
 *  Animated sprites: set frames > 1 and provide a horizontal film-strip PNG
 *  (all frames side by side, each `frameW` wide). fps = playback speed.
 * ============================================================================
 */

enum class Phys { STATIC, SWING, BOB, SWAY, PATH }

data class SpriteDef(
    val res: String,          // drawable name, e.g. "meadow_spr_lantern"
    val fx: Float,            // horizontal position, fraction of drawer width
    val fy: Float,            // vertical position, fraction of drawer height
    val physics: Phys = Phys.STATIC,
    val anchorX: Float = 0.5f, // pivot point inside the sprite (0-1)
    val anchorY: Float = 0.0f, // 0 = top edge (hanging), 1 = bottom (planted)
    val frames: Int = 1,       // >1 = film-strip animation
    val fps: Int = 8,
    val amp: Float = 20f,      // PATH: travel distance (logical px) / SWAY: degrees
    val speed: Float = 1f,     // physics speed multiplier
    val scale: Float = 1f      // extra scale on top of global pixel scale
)

data class ParticleDef(
    val color: Int,
    val color2: Int = color,
    val everyNFrames: Int = 6,
    val vyMin: Float = -30f, val vyMax: Float = -60f, // logical px / sec
    val vxJitter: Float = 15f,
    val life: Float = 2f,
    val sizePx: Float = 1.2f,  // in logical pixels
    val fromTop: Boolean = false // spawn at top (rain/petals) or bottom (embers)
)

data class ThemeManifest(
    val key: String,           // asset prefix: "fire", "ocean", ...
    val sprites: List<SpriteDef>,
    val particles: List<ParticleDef> = emptyList(),
    val hasOverlay: Boolean = false
)

object PixelThemes {

    // ------------------------------------------------------------------ FIRE
    private val FIRE = ThemeManifest(
        key = "fire",
        sprites = listOf(
            SpriteDef("fire_spr_lantern", fx = 0.30f, fy = -0.005f, physics = Phys.SWING, anchorY = 0f, speed = 1.1f),
            SpriteDef("fire_spr_branch", fx = 0.74f, fy = -0.012f, physics = Phys.SWAY, anchorX = 0.2f, anchorY = 1f, amp = 4f, speed = 0.5f),
            SpriteDef("fire_anim_flame", fx = 0.075f, fy = 0.965f, frames = 4, fps = 9),
            SpriteDef("fire_anim_flame", fx = 0.90f, fy = 0.965f, frames = 4, fps = 11)
        ),
        particles = listOf(
            ParticleDef(color = 0xFFFFB347.toInt(), color2 = 0xFFFF4500.toInt(),
                everyNFrames = 4, vyMin = -25f, vyMax = -55f, life = 2.2f)
        )
    )

    // ----------------------------------------------------------------- OCEAN
    private val OCEAN = ThemeManifest(
        key = "ocean",
        sprites = listOf(
            SpriteDef("ocean_anim_fish", fx = 0.2f, fy = 0.30f, physics = Phys.PATH, frames = 2, fps = 5, amp = 70f, speed = 0.55f),
            SpriteDef("ocean_anim_fish", fx = 0.6f, fy = 0.62f, physics = Phys.PATH, frames = 2, fps = 6, amp = 55f, speed = 0.8f),
            SpriteDef("ocean_spr_jelly", fx = 0.85f, fy = 0.10f, physics = Phys.BOB, speed = 0.7f),
            SpriteDef("ocean_spr_kelp", fx = 0.10f, fy = 1.0f, physics = Phys.SWAY, anchorY = 1f, amp = 5f, speed = 0.6f),
            SpriteDef("ocean_spr_kelp", fx = 0.55f, fy = 1.0f, physics = Phys.SWAY, anchorY = 1f, amp = 6f, speed = 0.45f)
        ),
        particles = listOf(
            ParticleDef(color = 0x9980DEEA.toInt(), everyNFrames = 7,
                vyMin = -12f, vyMax = -28f, vxJitter = 6f, life = 3f)
        )
    )

    // ----------------------------------------------------------------- CYBER
    private val CYBER = ThemeManifest(
        key = "cyber",
        sprites = listOf(
            SpriteDef("cyber_spr_sign", fx = 0.22f, fy = -0.005f, physics = Phys.SWING, anchorY = 0f, speed = 1.3f),
            SpriteDef("cyber_anim_screen", fx = 0.80f, fy = 0.015f, frames = 3, fps = 4),
            SpriteDef("cyber_spr_cable", fx = 0.02f, fy = 0.42f, physics = Phys.SWAY, anchorX = 0.5f, anchorY = 0f, amp = 2.5f, speed = 0.8f)
        ),
        particles = listOf(
            ParticleDef(color = 0xAA6EC6FF.toInt(), color2 = 0x8800E5FF.toInt(),
                everyNFrames = 2, vyMin = 160f, vyMax = 260f, vxJitter = 4f,
                life = 1.4f, sizePx = 0.8f, fromTop = true) // rain
        )
    )

    // --------------------------------------------------------------- ENCHANT
    private val ENCHANT = ThemeManifest(
        key = "enchant",
        sprites = listOf(
            SpriteDef("enchant_spr_shard", fx = 0.18f, fy = 0.20f, physics = Phys.BOB, speed = 0.5f),
            SpriteDef("enchant_spr_shard", fx = 0.78f, fy = 0.55f, physics = Phys.BOB, speed = 0.35f, scale = 0.7f),
            SpriteDef("enchant_anim_rune", fx = 0.5f, fy = 0.82f, frames = 4, fps = 3)
        ),
        particles = listOf(
            ParticleDef(color = 0xCCE040FB.toInt(), color2 = 0xAA00BCD4.toInt(),
                everyNFrames = 5, vyMin = -8f, vyMax = -20f, vxJitter = 10f, life = 3f)
        )
    )

    // -------------------------------------------------------------- GRIMOIRE
    private val GRIMOIRE = ThemeManifest(
        key = "grimoire",
        sprites = listOf(
            SpriteDef("grimoire_spr_pendulum", fx = 0.70f, fy = 0.995f, physics = Phys.SWING, anchorY = 0f, speed = 0.8f),
            SpriteDef("grimoire_anim_gear", fx = 0.10f, fy = 0.035f, frames = 4, fps = 6),
            SpriteDef("grimoire_anim_gear", fx = 0.88f, fy = 0.60f, frames = 4, fps = 4, scale = 0.75f)
        ),
        particles = listOf(
            ParticleDef(color = 0x66ECEFF1.toInt(), everyNFrames = 8,
                vyMin = -14f, vyMax = -30f, vxJitter = 8f, life = 2.5f, sizePx = 1.8f) // steam
        )
    )

    // ----------------------------------------------------------------- CROWN
    private val CROWN = ThemeManifest(
        key = "crown",
        sprites = listOf(
            SpriteDef("crown_spr_banner", fx = 0.26f, fy = -0.008f, physics = Phys.SWING, anchorY = 0f, speed = 0.9f),
            SpriteDef("crown_spr_chain", fx = 0.80f, fy = -0.005f, physics = Phys.SWING, anchorY = 0f, speed = 1.2f),
            SpriteDef("crown_anim_torch", fx = 0.06f, fy = 0.028f, frames = 4, fps = 8),
            SpriteDef("crown_anim_torch", fx = 0.90f, fy = 0.028f, frames = 4, fps = 10)
        ),
        particles = listOf(
            ParticleDef(color = 0x88FFD700.toInt(), everyNFrames = 7,
                vyMin = -6f, vyMax = -16f, vxJitter = 6f, life = 3f, sizePx = 0.9f)
        )
    )

    // ---------------------------------------------------------------- MEADOW
    private val MEADOW = ThemeManifest(
        key = "meadow",
        sprites = listOf(
            SpriteDef("meadow_spr_lantern", fx = 0.24f, fy = -0.006f, physics = Phys.SWING, anchorY = 0f, speed = 1f),
            SpriteDef("meadow_spr_vine", fx = 0.66f, fy = -0.01f, physics = Phys.SWAY, anchorY = 0f, amp = 3f, speed = 0.4f),
            SpriteDef("meadow_anim_bee", fx = 0.3f, fy = 0.25f, physics = Phys.PATH, frames = 2, fps = 12, amp = 60f, speed = 1.1f),
            SpriteDef("meadow_anim_bee", fx = 0.6f, fy = 0.7f, physics = Phys.PATH, frames = 2, fps = 14, amp = 45f, speed = 0.8f),
            SpriteDef("meadow_anim_butterfly", fx = 0.75f, fy = 0.16f, physics = Phys.PATH, frames = 2, fps = 6, amp = 30f, speed = 0.4f)
        ),
        particles = listOf(
            ParticleDef(color = 0xCCFFC1CC.toInt(), color2 = 0xAAE91E63.toInt(),
                everyNFrames = 9, vyMin = 12f, vyMax = 30f, vxJitter = 14f,
                life = 4f, fromTop = true), // drifting petals
            ParticleDef(color = 0xCCFFF176.toInt(), everyNFrames = 12,
                vyMin = -4f, vyMax = -10f, vxJitter = 8f, life = 3f, sizePx = 0.8f) // fireflies
        ),
        hasOverlay = true // god rays
    )

    private val map = mapOf(
        "FIRE" to FIRE, "OCEAN" to OCEAN, "CYBER" to CYBER, "ENCHANT" to ENCHANT,
        "GRIMOIRE" to GRIMOIRE, "CROWN" to CROWN, "MEADOW" to MEADOW
    )

    fun byName(name: String): ThemeManifest = map[name] ?: FIRE
}
