import SpriteKit

/// Wears out one part of the 3D view at a time, to find what crashes RealityKit's drawing thread.
/// Launch with `-shot hunt -hunt flats|shots|foes|ghosts|opacity|rooms|laps|all`.
enum Hunt {
    private static let what = UserDefaults.standard.string(forKey: "hunt") ?? "all"
    private static var clock: CGFloat = 0, foeClock: CGFloat = 0, roomClock: CGFloat = 0, beat: CGFloat = 0
    private static var made = 0

    private static func on(_ s: String) -> Bool { what == s || what == "all" }

    /// Who a room of the lap tests holds, as in play: that realm's foes, and now and then its guardian.
    /// `laps` brings them in, `loads` only loads their models.
    static func cast(_ depth: Int) -> [EnemyKind] {
        guard what == "laps" || what == "loads" else { return [] }
        let sets: [[EnemyKind]] = [[.imp, .hound, .slagcaster, .wisp], [.archer, .crawler, .warden, .priest], [.stalker, .gloomeye, .brute, .imp]]
        return sets[depth % 3] + (made % 5 == 0 ? [.boss] : [])
    }

    static func step(_ g: GameScene, _ dt: CGFloat) {
        guard let p = g.player, let room = g.room else { return }
        clock += dt
        beat += dt
        if beat > 20 {
            beat = 0
            NSLog("CHECK hunt %@ %ds made %d, %d MB, in 3D %@", what, Int(clock), made, Stage3D.megabytes(), g.stage?.census ?? "")
        }
        let c = CGPoint(x: room.bounds.midX, y: room.bounds.midY)
        let hue = UIColor(hue: rnd(0, 1), saturation: 0.8, brightness: 1, alpha: 1)
        func spot() -> CGPoint { c + CGPoint(x: rnd(-260, 260), y: rnd(-260, 260)) }
        if on("flats") {
            for _ in 0..<3 { g.attackVisual(at: spot(), angle: rnd(0, 6), range: 90, arcDeg: 120, color: hue, finisher: false) }
            g.shockwave(at: spot(), radius: 80, color: hue)
            g.splat(at: spot(), size: 60, color: hue, alpha: 0.7, fade: 0.3)
            made += 5
        }
        if on("shots") {
            for _ in 0..<3 {
                g.spawnProjectile(at: spot(), vel: CGPoint(angle: rnd(0, 6), length: 200), damage: 0, hostile: false, texture: Tex.orb(),
                                  size: CGSize(width: 24, height: 24), radius: 9, color: hue, life: 0.3)
            }
            made += 3
        }
        if on("ghosts") {
            g.afterimage()
            made += 1
        }
        if on("opacity") {
            p.alpha = 0.5 + 0.45 * sin(clock * 20)
            for e in g.enemies { e.alpha = 0.5 + 0.45 * sin(clock * 23) }
        }
        if on("foes") {
            foeClock -= dt
            for e in g.enemies {
                e.stun = 1
                if chance(0.2) {
                    e.sprite.color = chance(0.5) ? .white : .red
                    e.sprite.colorBlendFactor = rnd(0, 1)
                }
            }
            if foeClock <= 0 {
                foeClock = 0.15
                let kinds: [EnemyKind] = [.imp, .archer, .wisp, .brute, .hound]
                g.finishSpawn(kinds.randomElement() ?? .imp, at: spot())
                made += 1
                let live = g.enemies.filter { $0.alive }
                if live.count > 5 { g.killEnemy(live[0], rewards: false) }
            }
        }
        if on("rooms") || what == "laps" || what == "loads" {
            roomClock += dt
            if roomClock > 2.5 {
                roomClock = 0
                g.runData.depth = (g.runData.depth + 1) % 3
                made += 1
                g.buildRoom()
                if what == "laps" { for k in cast(g.runData.depth) { g.finishSpawn(k, at: spot()) } }
                NSLog("CHECK hunt %@ room %d realm %d, %d MB, %@", what, made, g.runData.depth, Stage3D.megabytes(), g.stage?.census ?? "")
            }
        }
    }
}
