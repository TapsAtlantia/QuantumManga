# QuantumManga

A manga & light-novel reader for Android with a living pixel-art drawer.

One app for MangaFire, MangaDex, NovelUpdates, Novelous, RoyalRoad, HoneyFeed
and Archive of Our Own — wrapped in a themed UI where every site gets its own
animated pixel-art world: parallax vistas, physics-driven lanterns and chains
that swing when you open the drawer, swimming fish, buzzing bees, god rays,
sloshing waves. Built-in ad blocking, screen filters, and text zoom.

## Download

Grab the latest APK from the **[Releases page](../../releases/latest)**, or
from the download site (see the repository's website link).

On your phone:
1. Download `QuantumManga.apk`
2. Tap it — Android will ask you to allow installs from your browser (one-time)
3. Install, open, read

## The pixel art is editable

All drawer art is plain PNG files in `app/src/main/res/drawable-nodpi/` —
open them in Aseprite / Piskel / LibreSprite, repaint, rebuild. The engine
(`PixelArtView`, `PixelBackView`) only positions and animates them; what goes
where is configured in `PixelThemeManifest.kt`. See `PIXEL_ART_GUIDE.md`.

## Building

Open in Android Studio and run, or:

```
./gradlew assembleDebug
```

Release builds are signed with a local `keystore.properties` (not in the repo).
