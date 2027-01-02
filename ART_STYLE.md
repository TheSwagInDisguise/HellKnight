# HellKnight art style

Hand-painted dark gothic miniatures on a board: moody pools of light, rich materials, punchy combat. Stylised, not photoreal. Everything is original.

**What must stand out, in order:** the knight, enemies and danger, pickups and doors, the room, the background.

## Colour

| Realm | Main (stone) | Secondary (light) | Accent (small touches) |
|---|---|---|---|
| Cinder Halls | charcoal | orange fire | dark iron |
| Ossuary Wastes | weathered olive | pale bone | acid green |
| Abyssal Throne | blue-black | violet magic | cold silver, old gold |

- The stone carries the realm's main colour. The light that falls on it is close to neutral; colour comes from fire, magic and glowing things.
- From dark to light: floor, walls, blocks and pillars, props, characters. The floor is the quietest surface in the room.
- Hostile shots and telegraphs keep their own colours. No decoration may use them at that brightness.

## Materials

- Rough by default. Shine belongs to standing water, metal and crystal, and is a way to find them.
- Floors are 0.7 to 0.95 rough; worn slabs a little smoother; wet patches about 0.2.
- Slabs are flat on top with small chipped edges. A cushion-shaped slab catches a lamp in its middle.
- Corners are dark: ambient occlusion is painted into the colour of every model.

## Floor

- Plain slabs first. Cracked, worn and wet ones are chosen by the room's seed. A laid border runs along the edges.
- One emblem near the middle of a room, sometimes a second. Never more.

## Light

- One soft sun with shadows, a lamp that follows the knight, and up to five real lights for torches and spells.
- A low rim light from behind draws an edge round characters. It must stay away from the floor's mirror angle (about 30 degrees up).
- Only things that are lights may glow.

## Effects

- One colour per meaning: hits take the boon's colour, enemies die in their own colour, the floor marks of an attack are always red.
- Brief. A normal hit is over in 0.2 s, a heavy one in 0.4 s. Sparks fly away from the knight, so the next wind-up stays in view.
- A weapon trail lies on exactly the ground it strikes.
- Nothing that is being drawn has its material changed. Lava, flames and burning bodies run on the renderer's own clock.
- Beyond the room: dark, dull, misty, and on the camera's side always below the floor.

## Budgets

Enemies 8-15k triangles, bosses 30-40k. Colour and normal maps are 1024 (2048 for bosses and room kits); roughness, metal and the kits' glow maps are half that.

## Where things are

- Settings per realm, and switches for each effect: `HellKnight/Sources/Render3D/Look.swift`
- Models: `tools/assetgen` (`python export.py <asset> --work <dir>`)
- Comparison pictures: `-shot empty0|1|2` and `-shot fight0|1|2` always use the same hall, one for each realm.
