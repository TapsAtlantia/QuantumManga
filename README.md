# QuantumManga

Seven manga, light-novel and fanfic sites in one Android app, with ad and popup blocking.

> **This app was written by AI.** Claude Code wrote the Kotlin, the ad-blocking rules and the
> artwork generators in this repository. The full source is here for you to read, and you
> should read it before you install an APK from a stranger on the internet. No analytics, no
> telemetry, no accounts.

## Download

Grab the latest APK from the **[Releases page](../../releases/latest)**, or from
**[tapsatlantia.github.io](https://tapsatlantia.github.io/)**.

On your phone:

1. Download `QuantumManga.apk`
2. Tap it — Android will ask you to allow installs from your browser (one-time)
3. Install, open, read

Android 7.0 or newer.

## What it does

- **Seven sites, one app.** MangaFire and MangaDex for manga, NovelUpdates and Novelous for
  light novels, RoyalRoad and HoneyFeed for web novels, Archive of Our Own for fanfic. Switch
  between them from the drawer on the right edge.
- **Blocks ads, popups and redirects.** Three layers, the way real blockers work: a domain
  blocklist matched against every request and its parent domains, URL pattern filters, and CSS
  element hiding. Popup windows never open, and redirect chains between chapters are stopped.
- **Image CDNs stay allowed.** Manga pages are served from rotating CDN domains that the
  blocker lets through, so pages are not left half-loaded.
- **Reading filters and text zoom.** Eye comfort in two strengths, sepia, extra dark,
  grayscale, stay-awake blue, and text size controls for novel sites.
- **Links out still work.** NovelUpdates sends you to translator sites by design, so outbound
  reading links are not intercepted.

## The drawer art is editable

Each site gets its own themed world. All of it is plain PNG files in
`app/src/main/res/drawable-nodpi/` — open them in Aseprite, Piskel or LibreSprite, repaint,
rebuild. The engine (`PixelArtView`, `PixelBackView`) only positions and animates them; what
goes where is configured in `PixelThemeManifest.kt`. See [PIXEL_ART_GUIDE.md](PIXEL_ART_GUIDE.md).

## Building

Open in Android Studio and run, or:

```
./gradlew assembleDebug
```

Release builds are signed with a local `keystore.properties` (not in the repo).

## Sibling app

[Quantum MTG](https://github.com/TapsAtlantia/QuantumMTG) — Moxfield, TCGplayer and XMage Nexus
in one app, same approach.
