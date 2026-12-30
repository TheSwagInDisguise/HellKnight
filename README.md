# HellKnight

An isometric action roguelike for iOS, written in Swift with RealityKit and SpriteKit. Fight your way out of a burning underworld, one chamber at a time.

The world is real-time 3D seen from a fixed angled camera: modelled characters, rooms and lighting in a dark gothic style, with its own stone, fire and glow colour for each area. The fighting itself runs on a flat plane, and the menus and on-screen controls are SpriteKit. All art, music and sound effects are made by the scripts in `tools/`, so the project has no external assets.

The original 2D ink-engraving look is still included: switch **Graphics** under **Settings** on the title screen. **Speed readout** there shows frame rate, worst frame and memory while you play.

## Features

- **Fast top-down combat.** Attack combos, a weapon special, a ranged cast, and a dash with invincibility frames that also cancels attacks. Hits use hit-stop, screen shake and haptics.
- **3 weapons:** *Cinderblade* (sweeping slashes and a spin attack), *Hellpike* (long thrusts and a thrown spear that pierces), *Doomfists* (fast punches and a ground slam). Each has two more versions to wake with Soul Shards, and each version plays differently.
- **5 infernal patrons offer boons.** Each patron applies its element to your Attack, Special, Cast or Dash, and also has its own passive blessings:
  - Ignar: Burn
  - Sereth: Chill
  - Kharos: Shock (chain lightning)
  - Mother Vey: Leech (healing)
  - Ombrae: Crits

  Carry gifts from two patrons and they may offer a **joint boon**, one for each pair.

  Boons come in four rarities: Common, Rare, Epic and Legendary.
- **Hand-designed arenas.** Room layouts include crosses, L-shaped halls, chasm bridges, block mazes and courtyards, and are randomly mirrored. Arenas are filled with:
  - stone blocks and pillars to fight around
  - chasms you can knock enemies into
  - burning pools that hurt anyone standing in them
  - timed spike traps
  - breakable urns full of gold
- **Branching path.** You choose your next chamber by the reward shown on its door. There are 2 or 3 doors to pick from:
  - boon, gold, Infernal Heart, Soul Shards, or the Hellforge Anvil
  - **Elite Chambers:** a harder fight that rewards a **Relic**
  - **Rest Shrines:** a fountain that heals you
  - **Cursed Altars:** a power-for-a-price bargain
  - an Ash Merchant shop on every depth
- **Relics:** run-long items such as Phoenix Feather (extra life), Gambler's Die (4 boon choices), Bloodstone (heal on kill) and more.
- **3 depths, each ending in a guardian boss.** Every boss has several attack patterns and an enraged second phase:
  - Cinder Halls
  - Ossuary Wastes
  - Abyssal Throne
- **Enemies:** imps (lunge at you), bone archers (shoot), brutes (charge), wisps (explode) and hex priests (fire bullet rings), and two more that live only in each realm:
  - Cinder Halls: cinder hounds and slagcasters, who lob burning pools
  - Ossuary Wastes: crawlers that dig under you and shield-bearing wardens you must get behind
  - Abyssal Throne: stalkers that step out of the dark and gloom eyes with a sweeping beam

  A **champion** waits in the fifth chamber of every realm.
- **A story that moves with you.** The patrons, the guardians and Oswin, the Keeper of Ash, say different things depending on how you last died, whom you follow and how often you have won.
- **Chambers with a task.** Some halls ask for more than a fight: **Hold Out** until the clock runs down, or break three **Bone Seals** that keep calling foes. Clearing any chamber without being hit pays extra gold.
- **Daily Descent.** One set of halls, foes and offers for everyone each day, with a set weapon, two vows and a starting relic. It keeps your best score and how many days in a row you have entered.
- **Endless descents.** After an escape you can go on with everything you carry, against far stronger foes. The escape counts either way.
- **Feats.** 26 goals that pay Soul Shards; four of them add new relics to find.
- **Chronicle.** Your last runs and your best times, in the Sanctum.
- **Vows.** Before a run you can take optional curses in the Sanctum, such as foes dealing more damage, extra foes, tougher bosses or pricier shops. Each one adds Heat, and every point of Heat earns +15% Soul Shards. Your highest Heat escape is recorded.
- **Meta-progression.** Soul Shards are kept when you die. Spend them at the *Altar of Embers* in the Sanctum hub on max health, damage, speed, extra dashes, revives and more.

- **Music that follows the fight.** Every realm has its own score, with a second layer that rises when foes appear, and each guardian has a theme.
- **Runs are saved** at every chamber door. Leave whenever you like and pick **Continue** on the title screen.
- **Settings** for volume, vibration, screen shake, button size and place, and left-handed play. A short guide teaches the controls on a first run.

## Controls (landscape)

| Input | Action |
|---|---|
| Left side of screen | Floating joystick to move |
| Big sword button | Attack (hold to keep the combo going) |
| Wind button | Dash |
| Hurricane button | Special |
| Flame button | Cast |
| `II` button | Pause / see your boons / abandon run |

Game controllers work too: left stick moves, X or right trigger attacks, A dashes, Y uses the special, B casts, Menu pauses.

Attacks and casts auto-aim at nearby enemies in the direction you're holding. With the joystick released, they aim at the nearest enemy.

## Getting the IPA

Every push also runs the game in the iOS Simulator and saves screenshots as a workflow artifact (Actions → the run → Artifacts → `screenshots-2d` and `screenshots-3d`).

Every push triggers the **Build IPA** GitHub Action, which runs on a macOS runner. It:

1. generates the Xcode project with XcodeGen,
2. builds an **unsigned** `HellKnight.ipa`,
3. uploads the IPA as a workflow artifact,
4. publishes it to the rolling **`latest`** release.

Download `HellKnight.ipa` from the repo's **Releases → latest** page, then sideload it. Any of these tools will sign it with your own Apple ID:

- AltStore / SideStore
- Sideloadly
- TrollStore (on supported iOS versions, no re-signing needed)

Requires iOS 18 or later.

## 3D art

Models, textures and animations are built by the Blender scripts in `tools/assetgen/` and stored in `HellKnight/Models3D/`. See [ASSETS.md](ASSETS.md) for sources, licences and how to rebuild them.

## 2D art

The 2D characters are skeletal rigs drawn in an ink style. They are rendered to animated sprite sheets in `HellKnight/Sprites/` by the generator in `tools/spritegen/`. To regenerate the sheets after changing a rig:

```sh
pip install skia-python numpy pillow
cd tools/spritegen && python build.py ../..
```

## Building locally (macOS)

```sh
brew install xcodegen
xcodegen generate
open HellKnight.xcodeproj
```
