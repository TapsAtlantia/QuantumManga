package com.example.quantummanga

import android.annotation.SuppressLint
import android.animation.AnimatorSet
import android.animation.ObjectAnimator
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.util.Log
import android.view.GestureDetector
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.animation.AccelerateDecelerateInterpolator
import android.view.animation.DecelerateInterpolator
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.webkit.WebChromeClient
import android.widget.ImageButton
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import java.io.BufferedReader
import java.io.InputStreamReader

class MainActivity : AppCompatActivity() {

    companion object {
        private const val TAG = "QuantumManga"
    }

    private lateinit var webView: WebView
    private lateinit var colorOverlay: View
    private lateinit var btnBack: ImageButton
    private lateinit var dropdownMenu: ViewGroup
    private lateinit var pixelArt: PixelArtView
    private lateinit var pixelBack: PixelBackView
    private lateinit var gestureDetector: GestureDetector
    private var menuOpen = false

    private var currentSite = "MangaFire"
    private var currentFilter = FilterMode.NONE
    private var handleAnimator: AnimatorSet? = null

    enum class FilterMode {
        NONE, EYE_COMFORT_LIGHT, EYE_COMFORT_STRONG, STAY_AWAKE, DARK_MODE, SEPIA, GRAYSCALE
    }

    // Site URLs
    private val sites = mapOf(
        "MangaFire" to "https://mangafire.to/",
        "MangaDex" to "https://mangadex.org/",
        "NovelUpdates" to "https://www.novelupdates.com/",
        "Novelous" to "https://novelous.net/",
        "RoyalRoad" to "https://www.royalroad.com/",
        "HoneyFeed" to "https://www.honeyfeed.fm/",
        "Archive of Our Own" to "https://archiveofourown.org/"
    )

    // ==================== AD BLOCKING ====================

    // Loaded from assets/adblock_domains.txt at startup — HashSet for O(1) lookup
    private lateinit var blockedDomains: HashSet<String>

    // Domains we NEVER block (our core sites + their CDNs + essential services)
    private val allowedDomains = setOf(
        // Core sites
        "mangafire.to", "mangadex.org",
        "novelupdates.com", "www.novelupdates.com",
        "novelous.net", "www.novelous.net",
        "royalroad.com", "www.royalroad.com",
        "honeyfeed.fm", "www.honeyfeed.fm",
        "archiveofourown.org",
        // MangaFire CDNs (serve actual manga images)
        "mfcdn1.xyz", "mfcdn2.xyz", "mfcdn3.xyz",
        "mfcdn.xyz",
        // MangaDex CDNs
        "mangadex.network", "uploads.mangadex.org", "api.mangadex.org",
        // Cloudflare / captcha (needed for site access)
        "cloudflare.com", "challenges.cloudflare.com",
        "hcaptcha.com", "recaptcha.net", "www.gstatic.com",
        "www.google.com",
        // Fonts / styles sites need
        "fonts.googleapis.com", "fonts.gstatic.com",
        "cdnjs.cloudflare.com", "cdn.jsdelivr.net",
        "unpkg.com",
    )

    // Navigation whitelist — only these domains can be navigated to (page loads / link clicks).
    // Any redirect or link to a domain NOT on this list is blocked.
    // This catches sneaky redirects to domains not in the blocklist.
    private val navigationAllowedDomains = setOf(
        // Our reading sites
        "mangafire.to",
        "mangadex.org",
        "novelupdates.com", "www.novelupdates.com",
        "novelous.net", "www.novelous.net",
        "royalroad.com", "www.royalroad.com",
        "honeyfeed.fm", "www.honeyfeed.fm",
        "archiveofourown.org",
        // Cloudflare / captcha challenges (some sites use these before showing content)
        "challenges.cloudflare.com",
        "hcaptcha.com",
    )

    /**
     * Check if a URL is allowed for top-level navigation.
     * Generous rule: our known sites are always allowed, and beyond that any
     * URL containing "manga" or "novel" is treated as a legitimate reading
     * destination (mirror domains, NovelUpdates -> translator sites, etc.).
     * Only clearly unrelated destinations (ad redirects to random domains)
     * stay blocked.
     */
    private fun isNavigationAllowed(url: String): Boolean {
        val lower = url.lowercase()
        if (!lower.startsWith("http://") && !lower.startsWith("https://")) return false
        val host = Uri.parse(url).host?.lowercase() ?: return false
        if (navigationAllowedDomains.any { host == it || host.endsWith(".$it") }) return true
        if (isBlockedHost(host)) return false
        return lower.contains("manga") || lower.contains("novel")
    }

    /**
     * Load blocked domains from assets/adblock_domains.txt into a HashSet.
     * This mimics how Pi-hole / Proton VPN NetShield loads hosts files.
     */
    private fun loadBlocklist(): HashSet<String> {
        val domains = HashSet<String>(4096)
        try {
            assets.open("adblock_domains.txt").use { stream ->
                BufferedReader(InputStreamReader(stream)).use { reader ->
                    reader.forEachLine { line ->
                        val trimmed = line.trim()
                        if (trimmed.isNotEmpty() && !trimmed.startsWith("#")) {
                            domains.add(trimmed.lowercase())
                        }
                    }
                }
            }
            Log.d(TAG, "Loaded ${domains.size} blocked domains")
        } catch (e: Exception) {
            Log.e(TAG, "Failed to load blocklist", e)
        }
        return domains
    }

    /**
     * Check if a hostname should be blocked.
     * Matches the exact hostname AND all parent domains against the blocklist.
     * This is how DNS-based blockers (Pi-hole, AdGuard DNS, Proton NetShield) work.
     *
     * Example: for "ads.track.example.com", checks:
     *   ads.track.example.com -> track.example.com -> example.com
     */
    private fun isBlockedHost(hostname: String?): Boolean {
        if (hostname == null) return false
        val host = hostname.lowercase()

        // Never block allowed domains
        if (allowedDomains.any { host == it || host.endsWith(".$it") }) return false

        // Check exact match
        if (host in blockedDomains) return true

        // Check parent domains (subdomain matching)
        val parts = host.split(".")
        for (i in 1 until parts.size - 1) {
            val parent = parts.subList(i, parts.size).joinToString(".")
            if (parent in blockedDomains) return true
        }

        return false
    }

    /**
     * Check URL for ad-like patterns (catches domains not in the blocklist).
     * This is the "network filter" layer, similar to EasyList pattern rules.
     */
    private fun hasAdPattern(url: String): Boolean {
        val lower = url.lowercase()
        // Only check path patterns, not domain (domain is checked by isBlockedHost).
        // Deliberately NO generic patterns like "click.php"/"go.php" — real site
        // features use those names and blocking them broke page loads.
        val pathPatterns = arrayOf(
            "/ads/", "/advert/", "/advertisement/",
            "/banners/",
            "ad_click", "ad_iframe", "adframe",
            "popunder", "popupurl",
            "aff_id=", "affiliate_id=",
        )
        return pathPatterns.any { lower.contains(it) }
    }

    /**
     * Determine if a request should be blocked.
     * Three layers like real adblockers:
     * 1. Allowlist check (never block core sites)
     * 2. Domain blocklist (like DNS blocking / Proton NetShield)
     * 3. URL pattern matching (like EasyList network filters)
     */
    private fun shouldBlockRequest(url: String): Boolean {
        val uri = Uri.parse(url)
        val host = uri.host?.lowercase() ?: return false

        // Layer 1: Allow core sites — plus any manga/novel host (mirror
        // domains and image CDNs the sites rotate through)
        if (allowedDomains.any { host == it || host.endsWith(".$it") }) return false
        if (host.contains("manga") || host.contains("novel")) return false

        // Layer 2: Domain blocklist
        if (isBlockedHost(host)) return true

        // Layer 3: URL pattern matching
        if (hasAdPattern(url)) return true

        return false
    }

    // CSS cosmetic filter — injected to hide ad elements.
    // This is the "element hiding" layer, like EasyList ## rules.
    private val cosmeticFilterCSS = """
        /* Common ad container classes */
        .ad, .ads, .advert, .advertisement, .ad-container, .ads-container,
        .ad-wrapper, .ad-banner, .ad-slot, .ad-unit, .ad-zone, .ad-block,
        .adsbygoogle, .adbanner, .adbox, .adspace, .adwidget,
        .sponsored, .sponsored-content, .promoted-content,
        [class*="ad-banner"], [class*="ad-slot"], [class*="ad-unit"],
        [class*="adcontainer"], [class*="adwrapper"],
        [id*="ad-banner"], [id*="ad-slot"], [id*="ad-unit"],
        [id*="adcontainer"], [id*="adwrapper"],
        [data-ad], [data-ads], [data-ad-slot], [data-ad-unit],
        [data-google-query-id],

        /* Ad iframes */
        iframe[src*="doubleclick"], iframe[src*="googlesyndication"],
        iframe[src*="ads"], iframe[src*="advert"],
        iframe[src*="banner"], iframe[src*="pop"],
        iframe[src=""], iframe[src="about:blank"],
        iframe[width="0"], iframe[height="0"],
        iframe[style*="display:none"], iframe[style*="visibility:hidden"],

        /* Popup overlays */
        .modal-backdrop, .overlay-ad, .popup-ad, .interstitial,
        [class*="popup-overlay"], [class*="modal-overlay"],
        [id*="popup-overlay"], [id*="modal-overlay"],

        /* Social widgets that track */
        .fb-like, .twitter-share, .social-share-popup
        {
            display: none !important;
            visibility: hidden !important;
            height: 0 !important;
            width: 0 !important;
            overflow: hidden !important;
            pointer-events: none !important;
        }
    """.trimIndent()

    // JS injection for popup/redirect prevention + DOM cleanup
    // This is the "scriptlet" layer, like uBlock Origin's scriptlet filters
    private val adBlockJS = """
        (function() {
            'use strict';
            if (window.__qmAdblock) return;
            window.__qmAdblock = true;

            // === 1. Block window.open (popup ads) ===
            var origOpen = window.open;
            window.open = function(url, name, features) {
                // Only allow if it looks like a same-site navigation
                if (url && (url.indexOf(location.hostname) !== -1 || url.startsWith('/'))) {
                    return origOpen.call(window, url, name, features);
                }
                console.log('[QM Adblock] Blocked window.open:', url);
                return null;
            };

            // === 2. Block alert/confirm/prompt (annoying popups) ===
            window.alert = function() {};
            window.confirm = function() { return false; };
            window.prompt = function() { return null; };

            // NOTE: no setTimeout/setInterval wrapping — inspecting every timer
            // callback broke legitimate site scripts (lazy loaders, readers)
            // and cost CPU on every call. Bad redirects are handled natively
            // by shouldOverrideUrlLoading instead.

            // === 5. Neuter anti-adblock detection ===
            // Fake that ads loaded successfully
            Object.defineProperty(window, 'adsbygoogle', {
                get: function() { return []; },
                set: function() {},
                configurable: true
            });
            Object.defineProperty(window, 'google_ad_status', {
                value: 1,
                writable: false,
                configurable: true
            });

            // === 6. Remove ad elements from DOM ===
            function removeAds() {
                // Remove suspicious iframes
                document.querySelectorAll('iframe').forEach(function(iframe) {
                    var src = (iframe.src || '').toLowerCase();
                    if (src === '' || src === 'about:blank' ||
                        src.indexOf('ad') !== -1 || src.indexOf('pop') !== -1 ||
                        src.indexOf('banner') !== -1 || src.indexOf('click') !== -1 ||
                        src.indexOf('doubleclick') !== -1 || src.indexOf('syndication') !== -1 ||
                        iframe.width === '0' || iframe.height === '0') {
                        iframe.remove();
                    }
                });

                // Remove fixed/sticky overlays covering the screen (popup pattern)
                document.querySelectorAll('div, section, aside').forEach(function(el) {
                    var style = window.getComputedStyle(el);
                    if ((style.position === 'fixed' || style.position === 'sticky') &&
                        parseInt(style.zIndex) > 999) {
                        var rect = el.getBoundingClientRect();
                        if (rect.width > window.innerWidth * 0.5 &&
                            rect.height > window.innerHeight * 0.3) {
                            // Don't remove actual content (reader, navigation)
                            var cls = ((el.className || '') + ' ' + (el.id || '')).toLowerCase();
                            if (cls.indexOf('reader') === -1 && cls.indexOf('chapter') === -1 &&
                                cls.indexOf('content') === -1 && cls.indexOf('manga') === -1 &&
                                cls.indexOf('nav') === -1 && cls.indexOf('menu') === -1 &&
                                cls.indexOf('header') === -1 && cls.indexOf('swiper') === -1) {
                                el.remove();
                                console.log('[QM Adblock] Removed overlay:', cls.substring(0, 50));
                            }
                        }
                    }
                });

                // Remove elements with ad-related classes/IDs
                var adSelectors = [
                    '.adsbygoogle', '[id^="google_ads"]', '[id^="div-gpt-ad"]',
                    '[class*="ad-banner"]', '[class*="ad-slot"]',
                    '[data-google-query-id]', '[data-ad-slot]',
                    '.popunder', '.popup-ad', '.interstitial-ad',
                ];
                adSelectors.forEach(function(sel) {
                    try {
                        document.querySelectorAll(sel).forEach(function(el) {
                            // Only remove if not inside actual content
                            if (!el.closest('.reader, .chapter, .content, #reader, #chapter, #content, .swiper')) {
                                el.remove();
                            }
                        });
                    } catch(e) {}
                });
            }

            // NOTE: no click interception — it blocked legitimate external
            // reading links (NovelUpdates links out to translator sites by
            // design). Truly bad navigations are stopped natively.

            // === 8. Observe DOM for injected ads — THROTTLED ===
            // Manga readers mutate the DOM constantly while images stream in;
            // running a full scan per mutation caused visible scroll jank.
            // Coalesce bursts into at most one scan per 1.5s.
            var cleanupPending = false;
            function scheduleCleanup() {
                if (cleanupPending) return;
                cleanupPending = true;
                setTimeout(function() {
                    cleanupPending = false;
                    removeAds();
                }, 1500);
            }
            var observer = new MutationObserver(scheduleCleanup);
            function startObserver() {
                observer.observe(document.body, { childList: true, subtree: true });
            }
            if (document.body) { startObserver(); }
            else { document.addEventListener('DOMContentLoaded', startObserver); }

            removeAds();

            console.log('[QM Adblock] Ad blocker active');
        })();
    """.trimIndent()

    // Empty response for blocked requests (1x1 transparent GIF for image requests)
    private val emptyResponse by lazy {
        WebResourceResponse("text/plain", "utf-8", "".byteInputStream())
    }
    private val emptyImageResponse by lazy {
        val pixel = byteArrayOf(
            0x47, 0x49, 0x46, 0x38, 0x39, 0x61, 0x01, 0x00,
            0x01, 0x00, 0x80.toByte(), 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x21, 0xF9.toByte(), 0x04, 0x01, 0x00,
            0x00, 0x00, 0x00, 0x2C, 0x00, 0x00, 0x00, 0x00,
            0x01, 0x00, 0x01, 0x00, 0x00, 0x02, 0x02, 0x44,
            0x01, 0x00, 0x3B
        )
        WebResourceResponse("image/gif", "binary", pixel.inputStream())
    }

    // ==================== LIFECYCLE ====================

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        supportActionBar?.hide()
        enableImmersiveMode()

        // Load blocklist from assets (like Pi-hole loads hosts file)
        blockedDomains = loadBlocklist()

        // Initialize theme system
        Themes.density = resources.displayMetrics.density

        initViews()
        setupWebView()
        setupGestureDetector()
        setupMenuClickListeners()
        setupBackNavigation()

        // Apply initial theme + start handle breathing animation
        Themes.all[currentSite]?.let { applyTheme(it) }
        startHandleAnimation()

        webView.loadUrl(sites[currentSite] ?: "https://mangafire.to/")
    }

    // ==================== WEBVIEW ====================

    @SuppressLint("SetJavaScriptEnabled")
    private fun setupWebView() {
        webView.apply {
            webViewClient = AdBlockingWebViewClient()

            // Block popups at WebChromeClient level
            webChromeClient = object : WebChromeClient() {
                override fun onCreateWindow(
                    view: WebView?, isDialog: Boolean,
                    isUserGesture: Boolean, resultMsg: android.os.Message?
                ): Boolean {
                    // Block ALL new window requests — this is how popup ads work
                    Log.d(TAG, "Blocked popup window (userGesture=$isUserGesture)")
                    return false
                }
            }

            settings.apply {
                javaScriptEnabled = true
                domStorageEnabled = true
                databaseEnabled = true
                useWideViewPort = true
                loadWithOverviewMode = true
                setSupportZoom(true)
                builtInZoomControls = true
                displayZoomControls = false
                // Disable popup features at the WebView engine level
                javaScriptCanOpenWindowsAutomatically = false
                setSupportMultipleWindows(false)
                // Compatibility mode: some manga image CDNs still serve over
                // HTTP; NEVER_ALLOW made those pages load with missing images
                mixedContentMode = WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE
                // Perf/battery: use HTTP cache normally, and never let videos
                // (usually ads) autoplay and burn CPU in the background
                cacheMode = WebSettings.LOAD_DEFAULT
                mediaPlaybackRequiresUserGesture = true
            }

            setInitialScale(100)
        }
    }

    /**
     * Custom WebViewClient that blocks ads at the network level.
     * Works like a combination of:
     * - DNS blocking (Proton VPN NetShield / Pi-hole) via shouldInterceptRequest
     * - EasyList network filters via URL pattern matching
     * - Cosmetic filtering via CSS/JS injection in onPageFinished
     */
    inner class AdBlockingWebViewClient : WebViewClient() {

        override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
            val url = request?.url?.toString() ?: return false

            // Only gate MAIN-FRAME navigations; blocking iframe navigations
            // breaks embedded readers and captcha widgets.
            if (request?.isForMainFrame != true) return false

            if (!isNavigationAllowed(url)) {
                Log.d(TAG, "Blocked navigation (not manga/novel related): ${Uri.parse(url).host}")
                return true
            }

            return false
        }

        override fun shouldInterceptRequest(view: WebView?, request: WebResourceRequest?): WebResourceResponse? {
            val url = request?.url?.toString() ?: return null

            // Never blank out the page document itself — top-level navigation
            // is already gated by shouldOverrideUrlLoading. Blocking it here
            // causes "I tapped a manga and nothing loaded" white screens.
            if (request?.isForMainFrame == true) return null

            if (shouldBlockRequest(url)) {
                // Return appropriate empty response based on request type
                val accept = request.requestHeaders?.get("Accept") ?: ""
                return if (accept.contains("image")) {
                    emptyImageResponse
                } else {
                    emptyResponse
                }
            }

            return null
        }

        override fun onPageFinished(view: WebView?, url: String?) {
            super.onPageFinished(view, url)

            // Inject CSS cosmetic filters (like EasyList ## element hiding rules)
            view?.evaluateJavascript("""
                (function() {
                    var style = document.createElement('style');
                    style.textContent = ${cosmeticFilterCSS.toJSString()};
                    (document.head || document.documentElement).appendChild(style);
                })();
            """.trimIndent(), null)

            // Inject JS ad blocker (like uBlock Origin scriptlets)
            view?.evaluateJavascript(adBlockJS, null)
        }
    }

    /** Escape a Kotlin string for use inside JS */
    private fun String.toJSString(): String {
        return "'" + this
            .replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace("\n", "\\n")
            .replace("\r", "") + "'"
    }

    // ==================== VIEWS ====================

    private fun initViews() {
        webView = findViewById(R.id.webView)
        colorOverlay = findViewById(R.id.colorOverlay)
        btnBack = findViewById(R.id.btnBack)
        dropdownMenu = findViewById(R.id.dropdownMenu)
        pixelArt = findViewById(R.id.pixelArt)
        pixelBack = findViewById(R.id.pixelBack)

        // parallax + physics react to menu scrolling
        findViewById<View>(R.id.drawerScroll).setOnScrollChangeListener { _, _, y, _, _ ->
            pixelArt.onMenuScroll(y)
            pixelBack.onMenuScroll(y)
        }

        findViewById<View>(R.id.menuHandle).setOnClickListener {
            if (menuOpen) closeMenuDrawer() else openMenuDrawer()
        }

        btnBack.setOnClickListener {
            if (webView.canGoBack()) {
                webView.goBack()
            }
        }
    }

    // ==================== MENU ====================

    private fun setupMenuClickListeners() {
        findViewById<TextView>(R.id.btnCloseMenu).setOnClickListener { closeMenuDrawer() }

        // Sites
        findViewById<TextView>(R.id.siteMangaFire).setOnClickListener { loadSite("MangaFire") }
        findViewById<TextView>(R.id.siteMangaDex).setOnClickListener { loadSite("MangaDex") }
        findViewById<TextView>(R.id.siteNovelUpdates).setOnClickListener { loadSite("NovelUpdates") }
        findViewById<TextView>(R.id.siteNovelous).setOnClickListener { loadSite("Novelous") }
        findViewById<TextView>(R.id.siteRoyalRoad).setOnClickListener { loadSite("RoyalRoad") }
        findViewById<TextView>(R.id.siteHoneyFeed).setOnClickListener { loadSite("HoneyFeed") }
        findViewById<TextView>(R.id.siteAO3).setOnClickListener { loadSite("Archive of Our Own") }

        // Screen Filters
        findViewById<TextView>(R.id.filterNone).setOnClickListener { setFilter(FilterMode.NONE) }
        findViewById<TextView>(R.id.filterEyeComfort).setOnClickListener { setFilter(FilterMode.EYE_COMFORT_LIGHT) }
        findViewById<TextView>(R.id.filterEyeComfortStrong).setOnClickListener { setFilter(FilterMode.EYE_COMFORT_STRONG) }
        findViewById<TextView>(R.id.filterStayAwake).setOnClickListener { setFilter(FilterMode.STAY_AWAKE) }
        findViewById<TextView>(R.id.filterDarkMode).setOnClickListener { setFilter(FilterMode.DARK_MODE) }
        findViewById<TextView>(R.id.filterSepia).setOnClickListener { setFilter(FilterMode.SEPIA) }
        findViewById<TextView>(R.id.filterGrayscale).setOnClickListener { setFilter(FilterMode.GRAYSCALE) }

        // Text Zoom
        findViewById<TextView>(R.id.btnZoomIn).setOnClickListener { webView.settings.textZoom += 10 }
        findViewById<TextView>(R.id.btnZoomOut).setOnClickListener { webView.settings.textZoom -= 10 }
        findViewById<TextView>(R.id.btnZoomReset).setOnClickListener { webView.settings.textZoom = 100 }

        // Actions
        findViewById<TextView>(R.id.btnHome).setOnClickListener { webView.loadUrl(sites[currentSite] ?: "https://mangafire.to/") }
        findViewById<TextView>(R.id.btnRefresh).setOnClickListener { webView.reload() }
    }

    private fun loadSite(siteName: String) {
        currentSite = siteName
        val url = sites[siteName] ?: return
        Themes.all[siteName]?.let { applyTheme(it) }
        webView.loadUrl(url)
        closeMenuDrawer()
    }

    private fun setFilter(mode: FilterMode) {
        currentFilter = mode
        val color = when (mode) {
            FilterMode.NONE -> Color.TRANSPARENT
            FilterMode.EYE_COMFORT_LIGHT -> Color.argb(60, 255, 200, 0)
            FilterMode.EYE_COMFORT_STRONG -> Color.argb(120, 255, 200, 0)
            FilterMode.STAY_AWAKE -> Color.argb(80, 0, 100, 255)
            FilterMode.DARK_MODE -> Color.argb(150, 0, 0, 0)
            FilterMode.SEPIA -> Color.argb(90, 200, 150, 100)
            FilterMode.GRAYSCALE -> Color.argb(100, 128, 128, 128)
        }
        colorOverlay.setBackgroundColor(color)
        colorOverlay.visibility = if (mode == FilterMode.NONE) View.GONE else View.VISIBLE
    }

    // ==================== MENU DRAWER ====================

    private fun openMenuDrawer() {
        if (menuOpen) return
        dropdownMenu.visibility = View.VISIBLE
        ObjectAnimator.ofFloat(dropdownMenu, "translationX", 284f, 0f).apply {
            duration = 280
            interpolator = DecelerateInterpolator(2f)
            addUpdateListener {
                pixelArt.onDrawerTx(dropdownMenu.translationX)
                pixelBack.onDrawerTx(dropdownMenu.translationX)
            }
            start()
        }
        animateDrawerOpen()
        pixelArt.startAnimating()
        pixelBack.startAnimating()
        menuOpen = true
    }

    private fun closeMenuDrawer() {
        if (!menuOpen) return
        ObjectAnimator.ofFloat(dropdownMenu, "translationX", 0f, 284f).apply {
            duration = 250
            interpolator = android.view.animation.AccelerateInterpolator(1.5f)
            addUpdateListener {
                pixelArt.onDrawerTx(dropdownMenu.translationX)
                pixelBack.onDrawerTx(dropdownMenu.translationX)
            }
            start()
            addListener(object : android.animation.AnimatorListenerAdapter() {
                override fun onAnimationEnd(animation: android.animation.Animator) {
                    dropdownMenu.visibility = View.GONE
                    pixelArt.stopAnimating()
                    pixelBack.stopAnimating()
                    menuOpen = false
                }
            })
        }
    }

    // ==================== GESTURE / NAVIGATION ====================

    private fun setupGestureDetector() {
        gestureDetector = GestureDetector(this, object : GestureDetector.SimpleOnGestureListener() {
            override fun onFling(
                e1: MotionEvent?, e2: MotionEvent,
                velocityX: Float, velocityY: Float
            ): Boolean {
                if (e1 != null) {
                    val deltaX = e2.x - e1.x
                    val absDeltaX = kotlin.math.abs(deltaX)
                    val absDeltaY = kotlin.math.abs(e2.y - e1.y)

                    if (absDeltaX > absDeltaY && absDeltaX > 100) {
                        if (menuOpen && deltaX < 0 && e1.x > displayMetrics.widthPixels - 100) {
                            closeMenuDrawer(); return true
                        }
                        if (!menuOpen && deltaX > 0 && e1.x < 100) {
                            openMenuDrawer(); return true
                        }
                    }
                }
                return false
            }
        })
        webView.setOnTouchListener { _, event ->
            gestureDetector.onTouchEvent(event)
            false
        }
    }

    private val displayMetrics: android.util.DisplayMetrics
        get() {
            val metrics = android.util.DisplayMetrics()
            windowManager.defaultDisplay.getMetrics(metrics)
            return metrics
        }

    private fun setupBackNavigation() {
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                when {
                    menuOpen -> closeMenuDrawer()
                    webView.canGoBack() -> webView.goBack()
                    else -> finish()
                }
            }
        })
    }

    // ==================== THEME SYSTEM ====================

    /**
     * Apply a site theme to the entire drawer UI.
     * Updates all drawables, colors, and text programmatically.
     * Each site gets a completely unique visual identity.
     */
    private fun applyTheme(theme: SiteTheme) {
        // Header — strong glow on title text
        val density = resources.displayMetrics.density
        findViewById<View>(R.id.drawerHeader).background = Themes.header(theme)
        findViewById<TextView>(R.id.headerLine1).apply {
            text = theme.headerTop
            setTextColor(theme.primary)
            setShadowLayer(theme.glowRadius * density * 1.5f, 0f, 0f, theme.glowColor)
        }
        findViewById<TextView>(R.id.headerLine2).apply {
            text = theme.headerBottom
            setTextColor(theme.text)
            setShadowLayer(theme.glowRadius * density, 0f, 0f, Themes.alpha(theme.primary, 0x80))
        }

        // Close button
        findViewById<TextView>(R.id.btnCloseMenu).apply {
            setTextColor(theme.danger)
            background = Themes.closeBtn(theme)
            setShadowLayer(3f * density, 0f, 0f, Themes.alpha(theme.danger, 0xA0))
        }

        // Drawer background
        dropdownMenu.background = Themes.drawerBg(theme)

        // Handle
        findViewById<View>(R.id.menuHandle).background = Themes.handle(theme)

        // Pixel art overlay + parallax vista
        pixelArt.setThemeByName(theme.pixelTheme)
        pixelBack.setThemeByName(theme.pixelTheme)

        // Section cards
        listOf(
            findViewById<ViewGroup>(R.id.cardBrowse),
            findViewById<ViewGroup>(R.id.cardDisplay),
            findViewById<ViewGroup>(R.id.cardActions),
        ).forEach { card ->
            card.background = Themes.card(theme)
            applyThemeToChildren(card, theme)
        }
    }

    /** Update text colors, ripples, dividers, and glow effects for all children in a card. */
    private fun applyThemeToChildren(card: ViewGroup, theme: SiteTheme) {
        val density = resources.displayMetrics.density
        var headerIdx = 0
        for (i in 0 until card.childCount) {
            val child = card.getChildAt(i)
            when (child.tag) {
                "divider" -> {
                    child.background = Themes.divider(theme)
                }
                "section_header" -> {
                    (child as? TextView)?.apply {
                        val color = if (headerIdx++ % 2 == 0) theme.primary else theme.secondary
                        setTextColor(color)
                        // Strong glow on section headers
                        setShadowLayer(theme.glowRadius * density * 1.2f, 0f, 0f, Themes.alpha(color, 0xB0))
                    }
                }
                else -> if (child is TextView) {
                    child.setTextColor(theme.text)
                    child.background = Themes.ripple(theme)
                    // Subtle glow on menu items
                    child.setShadowLayer(theme.glowRadius * density * 0.6f, 0f, 0f, Themes.alpha(theme.glowColor, 0x50))
                }
            }
        }
    }

    // ==================== ANIMATIONS ====================

    /** Handle breathing animation — pulsing alpha + subtle scale */
    private fun startHandleAnimation() {
        val handle = findViewById<View>(R.id.menuHandle)
        handleAnimator?.cancel()

        val alphaAnim = ObjectAnimator.ofFloat(handle, "alpha", 0.5f, 1f).apply {
            duration = 2000
            repeatCount = ObjectAnimator.INFINITE
            repeatMode = ObjectAnimator.REVERSE
        }
        val scaleY = ObjectAnimator.ofFloat(handle, "scaleY", 1f, 1.06f).apply {
            duration = 2000
            repeatCount = ObjectAnimator.INFINITE
            repeatMode = ObjectAnimator.REVERSE
        }

        handleAnimator = AnimatorSet().apply {
            playTogether(alphaAnim, scaleY)
            interpolator = AccelerateDecelerateInterpolator()
            start()
        }
    }

    /** Stagger animate drawer items when opening — slide + fade + scale pop-in */
    private fun animateDrawerOpen() {
        val container = findViewById<ViewGroup>(R.id.drawerContent) ?: return
        var delay = 80L
        for (i in 0 until container.childCount) {
            val child = container.getChildAt(i)
            child.animate().cancel()
            child.alpha = 0f
            child.translationX = 50f
            child.scaleX = 0.92f
            child.scaleY = 0.92f
            child.animate()
                .alpha(1f)
                .translationX(0f)
                .scaleX(1f)
                .scaleY(1f)
                .setDuration(300)
                .setStartDelay(delay)
                .setInterpolator(DecelerateInterpolator(2f))
                .start()
            delay += 60
        }
    }

    // ==================== IMMERSIVE MODE ====================

    private fun enableImmersiveMode() {
        window.decorView.systemUiVisibility = (
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
            or View.SYSTEM_UI_FLAG_FULLSCREEN
            or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            or View.SYSTEM_UI_FLAG_LAYOUT_STABLE
            or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
            or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
        )
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) enableImmersiveMode()
    }
}
