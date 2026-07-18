package com.example.quantummanga

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.RectF
import android.util.AttributeSet
import android.view.View
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin
import kotlin.random.Random

/**
 * ============================================================================
 *  PIXEL ART ENGINE — FRONT LAYER
 * ============================================================================
 *  Draws everything that sits IN FRONT of the menu text: the organic border
 *  frame, physics-driven sprites (lanterns, chains, fish, bees...), film-strip
 *  animations (flames, gears, runes...), ambient particles, and the light-
 *  shaft overlay.
 *
 *  The engine draws NO art of its own — every visual comes from PNG files in
 *  res/drawable-nodpi/ that you can repaint in any pixel editor. What goes
 *  where, and how it moves, is configured in PixelThemeManifest.kt.
 *  See PIXEL_ART_GUIDE.md for every file and its size.
 *
 *  Layout contract (LOGICAL pixels; 1 Lpx = drawerWidth / 180 device px):
 *    {theme}_edge_top.png     220 x 80   spans full width incl. corners;
 *                                        drawer top edge sits at strip y=30
 *    {theme}_edge_bottom.png  220 x 80   drawer bottom edge at strip y=50
 *    {theme}_edge_left.png    70 x 420   stretched between corner insets
 *    {theme}_edge_right.png   40 x 420
 *    {theme}_spr_*.png        any size   single sprite
 *    {theme}_anim_*.png       any size   horizontal film strip
 *    {theme}_overlay.png      180 x 300  drawn last, semi-transparent
 *
 *  The view extends past the drawer via negative layout margins, so border
 *  art and swinging sprites visibly spill out into the page.
 *
 *  Physics: SWING sprites are damped spring pendulums. Drawer fling velocity
 *  and menu scroll velocity feed them impulses, so opening the drawer kicks
 *  every hanging object into a natural swing that settles on its own.
 * ============================================================================
 */
class PixelArtView @JvmOverloads constructor(
    context: Context, attrs: AttributeSet? = null
) : View(context, attrs) {

    // ---- public API used by MainActivity ------------------------------------

    fun setThemeByName(name: String) {
        val m = PixelThemes.byName(name)
        if (m.key == key) return
        key = m.key
        manifest = m
        recycleAll()
        edgeTop = load("${m.key}_edge_top")
        edgeBottom = load("${m.key}_edge_bottom")
        edgeLeft = load("${m.key}_edge_left")
        edgeRight = load("${m.key}_edge_right")
        overlay = if (m.hasOverlay) load("${m.key}_overlay") else null
        spriteBitmaps = m.sprites.map { load(it.res) }
        spriteStates = Array(m.sprites.size) { SpriteState(phase = it * 1.7f) }
        particles.clear()
        invalidate()
    }

    fun startAnimating() {
        animating = true
        lastTime = 0L
        // settle cascade: every hanging object gets its own staggered kick so
        // the drawer opening feels like a gust just blew through the scene
        val m = manifest ?: return
        for (i in m.sprites.indices) {
            if (m.sprites[i].physics == Phys.SWING) {
                val dir = if (i % 2 == 0) 1f else -1f
                spriteStates[i].omega += dir * (2.2f + Random.nextFloat() * 1.6f + i * 0.3f)
            }
        }
        postInvalidateOnAnimation()
    }

    fun stopAnimating() {
        animating = false
        particles.clear()
    }

    fun onMenuScroll(y: Int) {
        val dy = y - lastScrollY
        lastScrollY = y
        scrollVel = (scrollVel * 0.5f + dy * 0.5f).coerceIn(-90f, 90f)
        if (!animating) invalidate()
    }

    fun onDrawerTx(tx: Float) {
        val dx = tx - lastDrawerTx
        lastDrawerTx = tx
        drawerVel = (drawerVel * 0.4f + dx * 0.6f).coerceIn(-120f, 120f)
    }

    // ---- state --------------------------------------------------------------

    private var key: String? = null
    private var manifest: ThemeManifest? = null
    private var animating = false

    private var edgeTop: Bitmap? = null
    private var edgeBottom: Bitmap? = null
    private var edgeLeft: Bitmap? = null
    private var edgeRight: Bitmap? = null
    private var overlay: Bitmap? = null
    private var spriteBitmaps: List<Bitmap?> = emptyList()
    private var spriteStates: Array<SpriteState> = emptyArray()

    private class SpriteState(
        var angle: Float = 0f,   // SWING/SWAY rotation, radians-ish
        var omega: Float = 0f,   // SWING angular velocity
        var phase: Float = 0f    // BOB/PATH personal phase offset
    )

    private class Particle(
        var x: Float, var y: Float, var vx: Float, var vy: Float,
        var life: Float, var maxLife: Float, val color: Int, val size: Float,
        val twinkle: Boolean
    )

    private val particles = ArrayList<Particle>(160)

    private var time = 0f
    private var frameNo = 0L
    private var lastTime = 0L
    private var scrollVel = 0f
    private var drawerVel = 0f
    private var lastScrollY = 0
    private var lastDrawerTx = 0f

    // crisp pixels: no anti-aliasing, no bitmap filtering (FilterQuality.None)
    private val paint = Paint().apply { isAntiAlias = false; isFilterBitmap = false }
    private val src = Rect()
    private val dst = RectF()

    // geometry: the view overflows the drawer by 60dp left, 30dp top/bottom
    private val density get() = resources.displayMetrics.density
    private val overLeft get() = 60f * density
    private val overTop get() = 30f * density
    private val drawerW get() = width - overLeft
    private val drawerH get() = height - overTop * 2
    private val L get() = drawerW / 180f   // 1 logical art pixel in device px

    // ---- asset loading ------------------------------------------------------

    private fun load(name: String): Bitmap? {
        val id = resources.getIdentifier(name, "drawable", context.packageName)
        if (id == 0) return null
        val opts = BitmapFactory.Options().apply { inScaled = false }
        return BitmapFactory.decodeResource(resources, id, opts)
    }

    private fun recycleAll() {
        edgeTop?.recycle(); edgeBottom?.recycle()
        edgeLeft?.recycle(); edgeRight?.recycle(); overlay?.recycle()
        spriteBitmaps.forEach { it?.recycle() }
        edgeTop = null; edgeBottom = null; edgeLeft = null; edgeRight = null
        overlay = null; spriteBitmaps = emptyList()
    }

    // ---- drawing helpers ----------------------------------------------------

    private fun drawBmp(c: Canvas, b: Bitmap, x: Float, y: Float, w: Float, h: Float, alpha: Int = 255) {
        src.set(0, 0, b.width, b.height)
        dst.set(x, y, x + w, y + h)
        paint.alpha = alpha
        c.drawBitmap(b, src, dst, paint)
        paint.alpha = 255
    }

    private fun drawStripFrame(c: Canvas, b: Bitmap, frame: Int, frames: Int,
                               x: Float, y: Float, w: Float, h: Float) {
        val fw = b.width / frames
        src.set(frame * fw, 0, (frame + 1) * fw, b.height)
        dst.set(x, y, x + w, y + h)
        c.drawBitmap(b, src, dst, paint)
    }

    /**
     * Water sloshing over the top border: two out-of-phase waves define the
     * surface, translucent teal fills down from it, and the crests carry foam.
     */
    private fun drawOceanSlosh(c: Canvas, dx0: Float, dy0: Float, dw: Float, l: Float) {
        val step = 2f * l
        var i = 0
        var x = dx0 - 6f * l
        while (x < dx0 + dw) {
            val surf = dy0 + 6f * l +
                    sin(time * 2.1f + i * 0.45f) * 3.2f * l +
                    sin(time * 3.6f + i * 1.15f) * 1.8f * l
            paint.color = 0x7034A0C8
            c.drawRect(x, surf, x + step, surf + 9f * l, paint)
            paint.color = 0x4A1C6BA0
            c.drawRect(x, surf + 9f * l, x + step, surf + 15f * l, paint)
            // foam on the crest, brightest where the wave is highest
            val crest = sin(time * 2.1f + i * 0.45f)
            if (crest > 0.25f) {
                val a = (140 + crest * 110).toInt().coerceAtMost(250)
                paint.color = 0x00AEE6FF or (a shl 24)
                c.drawRect(x, surf - l, x + step, surf, paint)
            }
            x += step; i++
        }
    }

    // ---- render loop --------------------------------------------------------

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        if (width == 0 || height == 0) return
        val m = manifest ?: return
        val now = System.nanoTime()
        val dt = if (lastTime == 0L) 0.016f else ((now - lastTime) / 1_000_000_000f).coerceAtMost(0.05f)
        lastTime = now
        time += dt
        frameNo++
        // impulses fade smoothly once input callbacks stop coming
        drawerVel *= 0.86f
        scrollVel *= 0.86f

        val l = L
        val dx0 = overLeft
        val dy0 = overTop
        val dw = drawerW
        val dh = drawerH

        // ---- 1. side edges first, so the corner strips overlap them ----
        edgeLeft?.let { b ->
            val inset = 60f * l
            drawBmp(canvas, b, dx0 - 40f * l, dy0 + inset, 70f * l, dh - inset * 2)
        }
        edgeRight?.let { b ->
            val inset = 60f * l
            drawBmp(canvas, b, dx0 + dw - 40f * l, dy0 + inset, 40f * l, dh - inset * 2)
        }
        // ---- 2. top & bottom strips with built-in corner art ----
        edgeTop?.let { b -> drawBmp(canvas, b, dx0 - 40f * l, dy0 - 30f * l, 220f * l, 80f * l) }
        edgeBottom?.let { b -> drawBmp(canvas, b, dx0 - 40f * l, dy0 + dh - 50f * l, 220f * l, 80f * l) }

        // ---- 2b. procedural signature effects, on top of the border art ----
        if (m.key == "ocean") drawOceanSlosh(canvas, dx0, dy0, dw, l)

        // ---- 3. sprites with physics ----
        val impulse = (drawerVel / dw * 3.2f) + (scrollVel / dh * 1.4f)
        for (i in m.sprites.indices) {
            val def = m.sprites[i]
            val b = spriteBitmaps.getOrNull(i) ?: continue
            val st = spriteStates[i]
            val frames = def.frames.coerceAtLeast(1)
            val fw = (b.width / frames) * l * def.scale
            val fh = b.height * l * def.scale
            var px = dx0 + def.fx * dw
            var py = dy0 + def.fy * dh
            var rotDeg = 0f
            var flip = false

            when (def.physics) {
                Phys.STATIC -> {}
                Phys.SWING -> {
                    st.omega += (-16f * st.angle - 2.2f * st.omega + impulse * 60f) * dt * def.speed
                    st.angle += st.omega * dt
                    st.angle = st.angle.coerceIn(-0.85f, 0.85f)
                    rotDeg = Math.toDegrees(st.angle.toDouble()).toFloat()
                }
                Phys.BOB -> {
                    py += sin(time * def.speed * 1.8f + st.phase) * 5f * l
                    px += cos(time * def.speed * 0.9f + st.phase) * 2f * l
                }
                Phys.SWAY -> {
                    rotDeg = sin(time * def.speed * 1.6f + st.phase) * def.amp +
                            impulse * 14f
                }
                Phys.PATH -> {
                    val travel = sin(time * def.speed * 0.5f + st.phase)
                    px += travel * def.amp * l
                    py += sin(time * def.speed * 1.7f + st.phase * 2f) * 4f * l
                    // face the direction of travel
                    flip = cos(time * def.speed * 0.5f + st.phase) < 0f
                }
            }

            val frame = if (frames > 1) ((time * def.fps).toInt() % frames) else 0
            canvas.save()
            canvas.translate(px, py)
            if (rotDeg != 0f) canvas.rotate(rotDeg)
            if (flip) canvas.scale(-1f, 1f)
            if (frames > 1) {
                drawStripFrame(canvas, b, frame, frames,
                    -def.anchorX * fw, -def.anchorY * fh, fw, fh)
            } else {
                drawBmp(canvas, b, -def.anchorX * fw, -def.anchorY * fh, fw, fh)
            }
            canvas.restore()
        }

        // ---- 4. particles ----
        if (animating) {
            for (pd in m.particles) {
                if (frameNo % pd.everyNFrames == 0L && particles.size < 140) {
                    val fromY = if (pd.fromTop) dy0 - 8f * l else dy0 + dh + 4f * l
                    val col = if (Random.nextBoolean()) pd.color else pd.color2
                    particles.add(Particle(
                        x = dx0 + Random.nextFloat() * dw,
                        y = fromY,
                        vx = (Random.nextFloat() - 0.5f) * 2f * pd.vxJitter * l,
                        vy = (pd.vyMin + Random.nextFloat() * (pd.vyMax - pd.vyMin)) * l,
                        life = pd.life, maxLife = pd.life,
                        color = col, size = pd.sizePx * l,
                        twinkle = pd.sizePx < 1f
                    ))
                }
            }
        }
        // scroll wind: fast flicks physically gust the particles sideways
        val gust = (-scrollVel * 0.35f) * l * dt * 8f
        val it = particles.iterator()
        while (it.hasNext()) {
            val p = it.next()
            p.x += (p.vx + sin(time * 1.3f + p.y * 0.01f) * 6f * l) * dt + gust
            p.y += p.vy * dt
            p.life -= dt
            if (p.life <= 0f || p.y < dy0 - 40f * l || p.y > dy0 + dh + 40f * l) { it.remove(); continue }
            var a = ((p.life / p.maxLife) * ((p.color ushr 24) and 0xff)).toInt()
            if (p.twinkle) a = (a * (0.55f + 0.45f * sin(time * 9f + p.x))).toInt().coerceAtLeast(0)
            paint.color = (p.color and 0x00FFFFFF) or (a shl 24)
            canvas.drawRect(p.x, p.y, p.x + p.size, p.y + p.size, paint)
        }

        // ---- 5. overlay (god rays), breathing gently ----
        overlay?.let { b ->
            val a = (110 * (1f + 0.12f * sin(time * 0.8f))).toInt().coerceIn(0, 255)
            drawBmp(canvas, b, dx0, dy0, 180f * l, 300f * l, a)
        }

        if (animating) postInvalidateOnAnimation()
    }

    override fun onDetachedFromWindow() {
        super.onDetachedFromWindow()
        recycleAll()
        particles.clear()
        key = null
        manifest = null
    }
}
