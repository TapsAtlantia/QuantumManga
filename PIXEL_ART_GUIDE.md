# Pixel Art Guide — how to draw your own themes

Every piece of art in the drawer is a plain PNG file in:

```
app/src/main/res/drawable-nodpi/
```

**Open any of them in a pixel editor, repaint it, save, rebuild the app. That's it.**
The engine only positions, layers and animates the images — it never draws its own art.

Recommended editors: **Aseprite** (paid), **LibreSprite** (free fork), **Piskel** (free, in-browser at piskelapp.com). All of them handle transparency and film strips well. Do NOT use editors that anti-alias your strokes (keep hard pixel edges) and always export with transparency (RGBA PNG).

---

## The layer sandwich (back → front)

```
1. {theme}_bg.png      far vista        — behind the menu text, parallax 12%
2. {theme}_mid.png     midground        — behind the menu text, parallax 35%
        ── menu text and cards render here ──
3. edge strips         organic border   — in front, spills outside the drawer
4. sprites + anims     physical objects — in front, physics-driven
5. particles           embers/rain/...  — engine-drawn dots (config only)
6. {theme}_overlay.png light shafts     — topmost, semi-transparent
```

When you scroll the menu, bg moves at 12% and mid at 35% of scroll speed (depth).
When the drawer slides open, both shift sideways slightly and SWING sprites get kicked.

## Scale

1 art pixel is drawn at `drawerWidth / 180` screen pixels (~5–6 real px). Art is scaled with **no filtering/anti-aliasing**, so your pixels stay perfectly crisp.

---

## Files per theme

Theme keys: `fire` (MangaFire), `ocean` (MangaDex), `cyber` (Archive of Our Own), `enchant` (Novelous), `grimoire` (NovelUpdates), `crown` (RoyalRoad), `meadow` (HoneyFeed).

### Backgrounds (behind text)

| File | Size | What it is |
|---|---|---|
| `{theme}_bg.png` | **180 × 640** | Opaque far vista. Sky/space/water gradient, distant silhouettes, glows. Bottom part may be cropped on short screens, top is always visible. |
| `{theme}_mid.png` | **180 × 640** | Transparent PNG layered over bg. Trunks, buildings, coral, columns — things closer than the vista. Leave most of it transparent. |

### Border frame (in front of text)

The drawer's edges. These are what killed the old "drawn with a ruler" look —
paint them with bumpy, irregular inner silhouettes and things sticking out.

| File | Size | Placement |
|---|---|---|
| `{theme}_edge_top.png` | **220 × 80** | Full width including both corners. The drawer's top edge sits at **y = 30** — everything above y30 spills OUT of the drawer, everything below hangs into it. Horizontal: x0–40 spills left of the drawer. |
| `{theme}_edge_bottom.png` | **220 × 80** | Mirror of top: drawer's bottom edge sits at **y = 50**. Below y50 spills out. |
| `{theme}_edge_left.png` | **70 × 420** | Left side between the corners. The drawer's left edge is at **x = 40** — left of x40 spills into the page. Slightly stretched/squished vertically per device, so avoid perfect circles here. |
| `{theme}_edge_right.png` | **40 × 420** | Right side (screen edge, no spill room). |

### Overlay (optional)

| File | Size | What it is |
|---|---|---|
| `{theme}_overlay.png` | **180 × 300** | Drawn over EVERYTHING at ~43% opacity, anchored to the drawer top. God rays, fog, moonbeams. Currently only `meadow` has one — add a file + set `hasOverlay = true` in `PixelThemeManifest.kt` to give another theme one. |

### Sprites (physics objects)

Any size you like. Single image = `{theme}_spr_name.png`.
Animated = `{theme}_anim_name.png` — a **film strip**: all frames side by side
horizontally, every frame the same width (e.g. 4 frames of 12×16 → a 48×16 png).

Current sprites and what the engine does with them:

| File | Frames | Physics |
|---|---|---|
| `fire_spr_lantern` | 1 | SWING — hangs from top border, swings when drawer opens / menu scrolls |
| `fire_spr_branch` | 1 | SWAY — gentle wind rock |
| `fire_anim_flame` | 4 | flame loop at the bottom corners |
| `ocean_anim_fish` | 2 | PATH — swims back & forth, auto-flips to face travel direction |
| `ocean_spr_jelly` | 1 | BOB — floats up/down |
| `ocean_spr_kelp` | 1 | SWAY, planted at the bottom |
| `cyber_spr_sign` | 1 | SWING — hanging neon sign |
| `cyber_anim_screen` | 3 | flickering data screen |
| `cyber_spr_cable` | 1 | SWAY — dangling cable |
| `enchant_spr_shard` | 1 | BOB — floating crystal (placed twice, one small) |
| `enchant_anim_rune` | 4 | rotating rune circle |
| `grimoire_spr_pendulum` | 1 | SWING — hangs off the BOTTOM border |
| `grimoire_anim_gear` | 4 | turning gear (placed twice) |
| `crown_spr_banner` | 1 | SWING |
| `crown_spr_chain` | 1 | SWING — gold chain with medallion |
| `crown_anim_torch` | 4 | torch flames at the top corners |
| `meadow_spr_lantern` | 1 | SWING — leafy lantern |
| `meadow_spr_vine` | 1 | SWAY — hanging vine |
| `meadow_anim_bee` | 2 | PATH — buzzing bee (placed twice) |
| `meadow_anim_butterfly` | 2 | PATH — slow flutter |

---

## Moving / adding / removing things

Open **`app/src/main/java/com/example/quantummanga/PixelThemeManifest.kt`** — it's
heavily commented. Each theme lists its sprites:

```kotlin
SpriteDef("meadow_spr_lantern", fx = 0.24f, fy = -0.006f, physics = Phys.SWING, anchorY = 0f)
```

- `fx`, `fy` — position as a fraction of the drawer (0–1). Negative/greater-than-1 = outside the drawer.
- `physics` — `STATIC`, `SWING`, `BOB`, `SWAY`, `PATH` (explained at the top of the file).
- `anchorX/anchorY` — the pivot point. `anchorY = 0` hangs from its top edge, `1` is planted on its bottom.
- `frames`, `fps` — film-strip animation.
- `amp` — PATH travel distance / SWAY degrees. `speed` — physics multiplier. `scale` — draw size multiplier.

**To add a new object:** drop `meadow_spr_mything.png` into `drawable-nodpi`, add one
`SpriteDef` line to the theme's list. Done. Particles (embers, rain, petals,
fireflies, steam, gold dust) are configured in the same file via `ParticleDef`.

---

## Regenerating starter art

`tools/generate_assets.py` produced the current placeholder art. **Rerunning it
overwrites your files**, so only run it per theme, and only for themes you haven't
painted yet:

```
python tools/generate_assets.py meadow        # just meadow
python tools/generate_assets.py               # everything (DANGER: overwrites all)
```

## Tips for matching the reference quality

- Use a small palette per theme (8–14 colors) and keep a consistent light source (top-left).
- Give every solid shape a 1px darker outline and a light rim on top/left edges.
- Break EVERY straight line: borders should wobble, spill, and have things growing off them.
- Dither (checkerboard two colors) for gradient transitions in the bg.
- Keep the mid layer mostly transparent — the depth comes from seeing bg move behind it.
