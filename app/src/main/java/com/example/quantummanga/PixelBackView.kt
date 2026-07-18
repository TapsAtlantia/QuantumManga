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

/**
 * ============================================================================
 *  PIXEL ART ENGINE — BACKGROUND LAYER
 * ============================================================================
 *  Sits BEHIND the menu text and draws the theme's vista in two parallax
 *  layers. When you scroll the menu, the far background creeps at 12% of the
 *  scroll speed and the midground at 35%, creating atmospheric depth.
 *  When the drawer slides open, both layers shift slightly sideways.
 *
 *  Editable assets (res/drawable-nodpi/):
 *    {theme}_bg.png   180 x 640  far vista  (sky, stars, distant city...)
 *    {theme}_mid.png  180 x 640  midground  (transparent PNG layered on top)
 * ============================================================================
 */
class PixelBackView @JvmOverloads constructor(
    context: Context, attrs: AttributeSet? = null
) : View(context, attrs) {

    private var key: String? = null
    private var bg: Bitmap? = null
    private var mid: Bitmap? = null
    private var animating = false
    private var scrollY = 0f
    private var drawerTx = 0f
    private var time = 0f

    private val paint = Paint().apply { isAntiAlias = false; isFilterBitmap = false }
    private val src = Rect(); private val dst = RectF()

    fun setThemeByName(name: String) {
        val m = PixelThemes.byName(name)
        if (m.key == key) return
        key = m.key
        bg?.recycle(); mid?.recycle()
        bg = load("${m.key}_bg")
        mid = load("${m.key}_mid")
        invalidate()
    }

    fun startAnimating() { animating = true; postInvalidateOnAnimation() }
    fun stopAnimating() { animating = false }

    fun onMenuScroll(y: Int) { scrollY = y.toFloat(); invalidate() }
    fun onDrawerTx(tx: Float) { drawerTx = tx; invalidate() }

    private fun load(name: String): Bitmap? {
        val id = resources.getIdentifier(name, "drawable", context.packageName)
        if (id == 0) return null
        val opts = BitmapFactory.Options().apply { inScaled = false }
        return BitmapFactory.decodeResource(resources, id, opts)
    }

    private fun drawLayer(c: Canvas, b: Bitmap, parallax: Float, sideShift: Float, drift: Float = 0f) {
        val scale = width / 180f
        val drawnH = b.height * scale
        // scroll the layer up by its parallax share, clamped so we never
        // run past the bottom of the image
        val maxShift = (drawnH - height).coerceAtLeast(0f)
        val shift = (scrollY * parallax).coerceIn(0f, maxShift)
        val x = drawerTx * sideShift
        src.set(0, 0, b.width, b.height)
        dst.set(x, -shift + drift, x + width, drawnH - shift + drift)
        c.drawBitmap(b, src, dst, paint)
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        if (width == 0 || height == 0) return
        if (animating) time += 0.016f
        // the midground breathes on a very slow sine so the vista never
        // looks frozen, even when the user isn't scrolling
        val idleDrift = kotlin.math.sin(time * 0.31f) * (width / 180f)
        bg?.let { drawLayer(canvas, it, 0.12f, 0.10f) }
        mid?.let { drawLayer(canvas, it, 0.35f, 0.22f, idleDrift) }
        if (animating) postInvalidateOnAnimation()
    }

    override fun onDetachedFromWindow() {
        super.onDetachedFromWindow()
        bg?.recycle(); mid?.recycle(); bg = null; mid = null; key = null
    }
}
