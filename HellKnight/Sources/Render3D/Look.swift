import UIKit
import simd

/// Every visual setting of the 3D view, one block per realm. Nothing here touches the rules of the game.
///
/// Each effect can be switched off on launch to see what it does, e.g. `-fx.bloom 0`:
/// bloom, grade, rim, torch (the pool lights), lamp (the knight's own light), sky, variants, emblem, trim,
/// lava, flames, fog, scenery, particles, trails, dissolve.
/// `-quality low` starts with the low-quality picture; phones that can't hold the pace get it by themselves.
struct Look {
    /// Main colour: the light that falls on the stone. Kept near neutral, so the stone's own colour shows.
    var sun: UIColor
    var sunPower: Float
    /// Secondary colour: fire, witch light or void light. `torchWhite` stops it from dyeing everyone in the room.
    var torchPower: Float
    var torchWhite: CGFloat
    /// The edge of light round characters. It comes in low from behind them, away from the floor's mirror angle.
    var rim: UIColor
    var rimPower: Float
    /// The light that follows the knight.
    var lamp: UIColor
    var lampPower: Float
    /// What metal and wet stone reflect: overhead, near the horizon, and a few bright windows.
    var sky: UInt32
    var horizon: UInt32
    var window: UInt32
    /// In stops: 1 is twice as bright.
    var skyPower: Float
    /// rgb multiply, and saturation.
    var tint: SIMD4<Float>
    var bloomFrom: Float
    var bloom: Float
    var vignette: Float
    var contrast: Float
    /// Chances in a hundred for cracked, worn and wet floor tiles; the rest are plain.
    var cracked: Int
    var worn: Int
    /// None for now: at this camera angle a wet tile mirrors the torches and glares.
    var wet: Int
    /// The glow of pools and falls (w: how open the crust is), and of flames.
    var heat: SIMD4<Float>
    var fire: SIMD4<Float>
    /// The mist that swallows pits and the edge of the world, and how thick it is.
    var fog: SIMD3<Float>
    var fogPower: Float
    /// What the distant ruins are painted in. Dark and dull, so they never compete with the room.
    var ruins: UIColor

    static func of(_ depth: Int) -> Look { realms[min(max(depth, 0), 2)] }

    private static let realms: [Look] = [
        // Cinder Halls: charcoal stone, orange fire, dark iron.
        Look(sun: UIColor(hex: 0xe6e2ea), sunPower: 4680, torchPower: 1.35, torchWhite: 0.12,
             rim: UIColor(hex: 0xff9a62), rimPower: 2600, lamp: UIColor(hex: 0xffe4c8), lampPower: 62000,
             sky: 0x3a3a46, horizon: 0x8a4a2a, window: 0xffd8b0, skyPower: 0.75,
             tint: SIMD4(1.02, 1.0, 0.98, 1.06), bloomFrom: 0.9, bloom: 0.7, vignette: 0.32, contrast: 0.24,
             cracked: 16, worn: 18, wet: 0,
             heat: SIMD4(1.0, 0.27, 0.035, 1.0), fire: SIMD4(1.0, 0.36, 0.06, 0), fog: SIMD3(0.050, 0.020, 0.012), fogPower: 0.95, ruins: UIColor(hex: 0x2a2320)),
        // Ossuary Wastes: weathered olive stone, pale bone, acid green.
        Look(sun: UIColor(hex: 0xf4f0e0), sunPower: 3900, torchPower: 1.35, torchWhite: 0.3,
             rim: UIColor(hex: 0xc4e0a0), rimPower: 2400, lamp: UIColor(hex: 0xfff0d8), lampPower: 62000,
             sky: 0x3c403a, horizon: 0x566a3e, window: 0xe8f0d0, skyPower: 0.75,
             tint: SIMD4(1.02, 1.0, 0.97, 0.98), bloomFrom: 0.9, bloom: 0.7, vignette: 0.32, contrast: 0.24,
             cracked: 18, worn: 16, wet: 0,
             heat: SIMD4(0.20, 0.78, 0.10, 0.9), fire: SIMD4(0.30, 0.90, 0.16, 0), fog: SIMD3(0.018, 0.032, 0.016), fogPower: 0.95, ruins: UIColor(hex: 0x23261d)),
        // Abyssal Throne: blue-black stone, violet magic, touches of cold silver and old gold.
        Look(sun: UIColor(hex: 0xdde6ff), sunPower: 4300, torchPower: 1.5, torchWhite: 0.25,
             rim: UIColor(hex: 0xa89cff), rimPower: 2400, lamp: UIColor(hex: 0xffecd8), lampPower: 66000,
             sky: 0x363c4c, horizon: 0x4c4480, window: 0xd8e4ff, skyPower: 0.8,
             tint: SIMD4(1.0, 1.0, 1.01, 1.0), bloomFrom: 0.9, bloom: 0.75, vignette: 0.3, contrast: 0.24,
             cracked: 12, worn: 18, wet: 0,
             heat: SIMD4(0.36, 0.18, 1.0, 0.9), fire: SIMD4(0.48, 0.28, 1.0, 0), fog: SIMD3(0.018, 0.016, 0.048), fogPower: 0.95, ruins: UIColor(hex: 0x1d2030)),
    ]

    // MARK: Switches

    static func on(_ effect: String) -> Bool {
        let key = "fx." + effect
        return UserDefaults.standard.object(forKey: key) == nil || UserDefaults.standard.bool(forKey: key)
    }

    /// Fewer lights, no bloom and no rim light. Changing it swaps no materials, so it is safe in the middle of a fight.
    static var low = UserDefaults.standard.string(forKey: "quality") == "low"

    /// Real lights for torches, spells and the like, besides the knight's own.
    static var poolLights: Int { on("torch") ? (low ? 3 : 5) : 0 }
}

/// Which floor piece goes where. Decided once per room from its seed, so a chamber always looks the same.
struct FloorPlan {
    struct Tile { var piece: String; var turn: Int }
    private(set) var tiles: [Int: Tile] = [:]
    /// Middle of each emblem, in ground units.
    private(set) var emblems: [CGPoint] = []

    static func key(_ c: Int, _ r: Int) -> Int { r * 1000 + c }

    /// `c`, `r` are the lower left cells of each 2x2 tile.
    init(_ room: Room, look: Look, hash: (Int, Int) -> Int) {
        func solid(_ c: Int, _ r: Int) -> Bool {
            let k = room.cell(c, r)
            return k == .floor || k == .block || k == .spikes
        }
        func whole(_ c: Int, _ r: Int, _ test: (Int, Int) -> Bool) -> Bool {
            test(c, r) && test(c + 1, r) && test(c, r + 1) && test(c + 1, r + 1)
        }
        let seed = hash(3, 5)
        var spots: [(c: Int, r: Int)] = []
        for r in stride(from: 0, to: room.rows, by: 2) {
            for c in stride(from: 0, to: room.cols, by: 2) where whole(c, r, solid) {
                // Edges that end in the void get the laid border: N, E, S, W as quarter turns to the left of north.
                let n = room.cell(c, r + 2) == .void && room.cell(c + 1, r + 2) == .void
                let e = room.cell(c + 2, r) == .void && room.cell(c + 2, r + 1) == .void
                let s = room.cell(c, r - 1) == .void && room.cell(c + 1, r - 1) == .void
                let w = room.cell(c - 1, r) == .void && room.cell(c - 1, r + 1) == .void
                let h = hash(c, r), turn = h / 7 % 4
                var t = Tile(piece: "floor\(h % 2)", turn: turn)
                if Look.on("trim"), n || e || s || w {
                    if n && e { t = Tile(piece: "corner", turn: 0) }
                    else if n && w { t = Tile(piece: "corner", turn: 1) }
                    else if s && w { t = Tile(piece: "corner", turn: 2) }
                    else if s && e { t = Tile(piece: "corner", turn: 3) }
                    else { t = Tile(piece: "trim", turn: n ? 0 : (w ? 1 : (s ? 2 : 3))) }
                } else if Look.on("variants") {
                    let roll = hash(c + 31, r + 17) % 100
                    if roll < look.cracked { t.piece = "crack" }
                    else if roll < look.cracked + look.worn { t.piece = "worn" }
                    else if roll < look.cracked + look.worn + look.wet { t.piece = "wet" }
                }
                tiles[FloorPlan.key(c, r)] = t
                if !t.piece.hasPrefix("trim"), t.piece != "corner", whole(c, r, { room.cell($0, $1) == .floor }) { spots.append((c, r)) }
            }
        }
        guard Look.on("emblem"), !spots.isEmpty else { return }
        // One emblem as near the middle of the room as the paving allows; some rooms have a second, well away from it.
        func middle(_ s: (c: Int, r: Int)) -> CGPoint {
            let q = room.cellRect(s.c, s.r)
            return CGPoint(x: q.maxX, y: q.maxY)
        }
        let centre = CGPoint(x: room.bounds.midX, y: room.bounds.midY)
        let marks = room.marks.map { room.center($0.c, $0.r) }
        let clear = spots.filter { s in marks.allSatisfy { $0.distance(to: middle(s)) > Room.cs * 1.2 } }
        guard let first = clear.min(by: { middle($0).distance(to: centre) < middle($1).distance(to: centre) }) else { return }
        tiles[FloorPlan.key(first.c, first.r)] = Tile(piece: "emblem", turn: 0)
        emblems = [middle(first)]
        if room.type != .boss, seed % 3 == 0 {
            let far = clear.filter { middle($0).distance(to: middle(first)) > Room.cs * 5 && abs(middle($0).x - centre.x) < Room.cs * 3 }
            if let second = far.max(by: { middle($0).y < middle($1).y }) {
                tiles[FloorPlan.key(second.c, second.r)] = Tile(piece: "emblem", turn: 0)
                emblems.append(middle(second))
            }
        }
    }
}
