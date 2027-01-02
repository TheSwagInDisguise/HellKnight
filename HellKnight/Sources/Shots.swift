import SpriteKit
import UIKit

/// Deterministic scenes for automated simulator screenshots.
/// Launch with `-shot <name>` (title, sanctum, game, slice, game1, game2, boon, boss, boss1, boss2, foes, pike, empty0-2, fight0-2, fists, shop, rest, altar);
/// add `-renderer 3d` for the 3D view.
enum ShotMode {
    static let name: String? = UserDefaults.standard.string(forKey: "shot")

    static func initialScene(size: CGSize) -> SKScene? {
        if Robot.on { return GameScene(size: size, runData: Robot.start()) }
        guard let shot = name else { return nil }
        switch shot {
        case "title", "settings":
            RunStore.clear()
            return TitleScene(size: size)
        case "resume":              // saves a full run, reads it back, and says whether it survived
            let r = RunState(weapon: .pike)
            r.depth = 1
            r.room = 2
            r.hp = 41
            r.nextReward = .boon(.rime)
            r.slots[.cast] = Boon(kind: .slot(.cast, .umbral), rarity: .epic)
            r.passives[.evasion] = .rare
            r.relics = [.crown, .moss]
            r.anvilTaken = ["wing"]
            RunStore.save(r)
            let b = RunStore.load()
            let same = b?.weapon == .pike && b?.depth == 1 && b?.room == 2 && b?.hp == 41 && b?.nextReward == .boon(.rime)
                && b?.slots[.cast]?.rarity == .epic && b?.slots[.cast]?.patron == .umbral && b?.passives[.evasion] == .rare
                && b?.relics == [.crown, .moss] && b?.anvilTaken == ["wing"]
            NSLog("CHECK saved run \(same ? "ok" : "BROKEN")")
            return TitleScene(size: size)
        case "guide":
            RunStore.clear()
            Settings.guideDone = false
            return GameScene(size: size, runData: RunState(weapon: .blade))
        case "talk":
            Meta.shared.data.said = []
            Meta.shared.data.met = [:]
            Meta.shared.data.runs = 0
            Meta.shared.data.history = []
            return SanctumScene(size: size)
        case "chronicle":
            Meta.shared.data.runs = 7
            Meta.shared.data.wins = 1
            Meta.shared.data.bestTimes = ["0": 1093]
            Meta.shared.data.history = [RunRecord(weapon: 0, form: 1, depth: 2, room: 6, won: true, time: 1093, heat: 3, kills: 148),
                                        RunRecord(weapon: 1, form: 2, depth: 1, room: 4, won: false, time: 611, heat: 0, kills: 83),
                                        RunRecord(weapon: 2, form: 0, depth: 0, room: 6, won: false, time: 402, heat: 0, kills: 47)]
            return SanctumScene(size: size)
        case "feats", "daily":
            Meta.shared.data.tally = ["kills": 612, "champions": 4, "flawless": 3, "boss0": 2, "boss1": 1, "seals": 5, "duos": 1]
            Meta.shared.data.feats = ["first", "reaper", "champ", "gorrath", "vexis"]
            return SanctumScene(size: size)
        case "sanctum", "vows":
            Meta.shared.data.forms = ["0.1"]
            Meta.shared.data.held = ["0": 1]
            Meta.shared.data.souls = 240
            Meta.shared.data.ranks = ["vigor": 2, "might": 1, "rebirth": 1]
            Meta.shared.data.runs = 7
            Meta.shared.data.wins = 1
            Meta.shared.data.bestDepth = 3
            Meta.shared.data.vows = ["pain": 1, "iron": 2, "fury": 1]
            return SanctumScene(size: size)
        default:
            let run = RunState(weapon: shot == "pike" ? .pike : (shot == "fists" ? .fists : .blade))
            run.gold = 186
            run.souls = 37
            run.slots[.attack] = Boon(kind: .slot(.attack, .pyre), rarity: .rare)
            run.slots[.dash] = Boon(kind: .slot(.dash, .tempest), rarity: .common)
            run.passives[.bloodPact] = .common
            if ["forms", "game2", "fists"].contains(shot) { run.form = 2 }
            if shot == "pike" { run.form = 1 }
            switch shot {
            case "game1":
                run.depth = 1
                run.room = 2
            case "game2":
                run.depth = 2
                run.room = 5
            case "boss", "speech":
                run.depth = 0
                run.room = 6
            case "boss1", "boss2":
                run.depth = shot == "boss1" ? 1 : 2
                run.room = 6
            case "foes":
                run.depth = 1
                run.room = 2
            case "foes2":
                run.depth = 0
                run.room = 2
            case "packed":      // the pause screen after many descents, with everything there is to carry
                run.lap = 5
                run.souls = 212
                run.paid = 1480
                run.damageMult = 14.34
                run.revives = 2
                run.slots[.special] = Boon(kind: .slot(.special, .pyre), rarity: .legendary)
                run.slots[.cast] = Boon(kind: .slot(.cast, .umbral), rarity: .common)
                for p in Passive.allCases { run.passives[p] = .legendary }
                run.duos = Duo.allCases
                run.relics = Relic.allCases
                run.room = 1
            case "empty0", "empty1", "empty2", "fight0", "fight1", "fight2":     // the same hall in each realm, for before and after
                run.depth = Int(shot.suffix(1)) ?? 0
                run.room = 2
            case "champ0", "champ1", "champ2":
                run.depth = shot == "champ1" ? 1 : (shot == "champ2" ? 2 : 0)
                run.room = 4
            case "hold", "seals":
                run.depth = shot == "seals" ? 1 : 0
                run.room = 2
            case "shop":
                run.depth = 2
                run.room = 3
            case "rest":
                run.room = 2
                run.nextReward = .rest
            case "burn0", "burn1", "burn2":
                run.depth = shot == "burn1" ? 1 : (shot == "burn2" ? 2 : 0)
                run.room = 1
            case "altar":
                run.depth = 1
                run.room = 2
                run.nextReward = .altar
            default:
                run.depth = 0
                run.room = 1
            }
            run.hp = run.maxHp * 0.72
            let g = GameScene(size: size, runData: run)
            g.shot = shot
            return g
        }
    }
}

extension GameScene {
    /// Shots that always use the same hall, so pictures can be compared side by side.
    var sameHall: Bool { ["slice", "empty", "fight", "burn"].contains { shot?.hasPrefix($0) == true } }

    /// Who a shot brings in, so their models are loaded with the room as they are in play. Without this they never burn away.
    var shotFoes: [EnemyKind] {
        guard let s = shot else { return [] }
        if s == "slice" { return [.imp] }
        if s.hasPrefix("champ") { return [.champion] }
        if s.hasPrefix("fight") { return [.imp, .brute, .archer, .wisp, .priest] }
        if s.hasPrefix("burn") { return GameScene.burnt }
        return []
    }
    /// Side by side in the burn shots, each further gone than the last.
    static let burnt: [EnemyKind] = [.imp, .archer, .brute, .priest, .boss]

    func setupShotRoom() {
        let b = room.bounds
        let c = CGPoint(x: b.midX, y: b.midY)
        if shot?.hasPrefix("empty") == true { return }
        if shot?.hasPrefix("burn") == true {
            for (i, k) in GameScene.burnt.enumerated() {
                finishSpawn(k, at: player.position + CGPoint(angle: CGFloat(i) * 0.62 - 0.45, length: 190))
                enemies.last?.stun = 100
                if let e = enemies.last { stage?.hold(e, burnt: 0.1 + 0.13 * Float(i)) }
            }
            return
        }
        if shot?.hasPrefix("fight") == true {       // nobody moves but the knight, so only the graphics can differ
            let set: [(EnemyKind, CGFloat, CGFloat)] = [(.imp, 90, 60), (.brute, 190, 30), (.archer, -170, 110), (.wisp, 40, 190), (.priest, -60, 210)]
            for (k, x, y) in set {
                finishSpawn(k, at: room.resolve(c + CGPoint(x: x, y: y - 60), 30))
                enemies.last?.stun = 1000
            }
            return
        }
        var kinds: [EnemyKind] = [.imp, .imp, .archer, .brute, .wisp]
        if runData.depth >= 1 { kinds.append(.priest) }
        if shot == "foes" { kinds = [.imp, .archer, .brute, .wisp, .priest] }
        if shot == "slice" { kinds = [.imp, .imp, .imp, .imp, .imp] }
        if shot == "foes2" { kinds = [.hound, .slagcaster, .crawler, .warden, .stalker, .gloomeye] }
        if let s = shot, s.hasPrefix("champ") {
            finishSpawn(.champion, at: CGPoint(x: b.midX, y: b.midY + 90))
            return
        }
        if task != .none {
            combatStarted = true
            startTask()
            finishSpawn(.imp, at: room.resolve(c + CGPoint(x: 160, y: 40), 30))
            return
        }
        if shot == "foes" || shot == "foes2" {         // a still line-up around the knight
            for (i, k) in kinds.enumerated() {
                finishSpawn(k, at: player.position + CGPoint(angle: CGFloat(i) * (shot == "foes2" ? 0.55 : 0.62) - 0.45, length: shot == "foes2" ? 200 : 175))
                enemies.last?.stun = 100
            }
            return
        }
        for (i, k) in kinds.enumerated() {
            let a = CGFloat(i) / CGFloat(kinds.count) * 2 * .pi + 0.4
            finishSpawn(k, at: room.resolve(c + CGPoint(angle: a, length: rnd(170, 280)), 40))
        }
        if shot == "packed" {
            run(.sequence([.wait(forDuration: 1), .run { [weak self] in self?.showPause() }]))
            return
        }
        if shot == "boon" {
            let m = SKNode()
            world.addChild(m)
            m.run(.sequence([.wait(forDuration: 1.2), .run { [weak self] in
                self?.collect(.boon(.pyre)) {}
            }]))
        }
    }

    func updateShot(_ dt: CGFloat) {
        shotTimer += dt
        player.invuln = 1.08      // a value where the untouchable blink is in its solid phase
        if shot == "foes" || shot == "foes2" { return }
        if shot == "hunt" { return Hunt.step(self, dt) }
        if shotTimer < 1.6 {
            controls.move = CGPoint(x: -0.2, y: 0.9)
        } else {
            controls.move = .zero
            if shot?.hasPrefix("empty") == true { return }
            if Int(shotTimer * 10) % 5 == 0 { controls.buffer[.attack] = 0.2 }
            if shotTimer > 3 && shotTimer < 3.1 { controls.buffer[.cast] = 0.2 }
            if shotTimer > 4.5 && shotTimer < 4.6 { controls.buffer[.special] = 0.2 }
        }
    }
}
