import SpriteKit

/// Plays a whole run by itself, for checking builds: launch with `-play 1`. Everything is the real game, except that
/// the knight is patched up instead of dying. Each chamber's time and damage taken go to the log.
final class Robot {
    static let on = UserDefaults.standard.bool(forKey: "play")

    private var place = ""
    private var clock: CGFloat = 0
    private var think: CGFloat = 0
    private var tap: CGFloat = 0
    private var goal = CGPoint.zero
    private var hp: CGFloat = 0
    private var lost: CGFloat = 0
    private var patched = 0
    private var met = Set<String>()
    private var stuck = 0
    private var quiet: CGFloat = 0           // how long since anything in the chamber changed
    private var seen = (hp: CGFloat(0), things: 0)
    private var finished = false

    static func start() -> RunState {
        Settings.guideDone = true
        RunStore.clear()
        return RunState(weapon: .blade)
    }

    private func report(_ g: GameScene) {
        guard !place.isEmpty else { return }
        NSLog("CHECK play %@ %ds lost %d patched %d gold %d foes %@", place, Int(clock), Int(lost), patched, g.runData.gold, met.sorted().joined(separator: ","))
    }

    func update(_ g: GameScene, _ dt: CGFloat) {
        guard !finished else { return }
        let run = g.runData
        if g.state == .choosing || g.state == .victory || g.state == .dead {
            tap += dt
            guard tap > 1.2, let o = g.overlay else { return }
            tap = 0
            if g.state != .choosing {
                report(g)
                NSLog("CHECK play %@ %@ time %d kills %d", g.state == .victory ? "ESCAPED" : "FINISHED", "\(g.state)", Int(run.time), run.kills)
                finished = true
            }
            var all: [Button] = []
            var queue: [SKNode] = [o]
            while let n = queue.popLast() {
                if let b = n as? Button, b.enabled { all.append(b) } else { queue += n.children }
            }
            (all.first { $0.label.text?.contains("DEEPER") == true || $0.label.attributedText?.string.contains("DEEPER") == true } ?? all.randomElement())?.onTap()
            return
        }
        tap = 0
        guard g.state == .playing, let p = g.player, let room = g.room else { return }
        if run.lap > 0 && run.room >= 2 {      // the way back down works; that is all it goes to see
            report(g)
            NSLog("CHECK play FINISHED second descent time %d kills %d", Int(run.time), run.kills)
            finished = true
            return
        }
        let now = "\(run.lap > 0 ? "lap\(run.lap) " : "")d\(run.depth) r\(run.room) \(run.roomType)\(g.task == .none ? "" : " \(g.task)")"
        if now != place {
            report(g)
            place = now
            clock = 0
            lost = 0
            patched = 0
            stuck = 0
            quiet = 0
            met = []
            hp = run.hp
        }
        clock += dt
        if run.hp < hp { lost += hp - run.hp }
        if run.hp < run.maxHp * 0.4 {
            run.hp = run.maxHp
            patched += 1
        }
        hp = run.hp

        think -= dt
        let foes = g.enemies.filter { $0.canHit }
        for e in g.enemies { met.insert("\(e.kind)") }
        let near = foes.min { $0.position.distance(to: p.position) < $1.position.distance(to: p.position) }
        if let e = near {
            goal = e.position
        } else if let k = g.pickups.first(where: { !$0.taken && !$0.isCoin && $0.price == 0 }) {
            goal = k.position
        } else if g.doorsOpen, let d = g.doors.first(where: { $0.isOpen }) {
            goal = CGPoint(x: d.position.x, y: room.bounds.maxY - 8)
        } else {
            goal = CGPoint(x: room.bounds.midX, y: room.bounds.midY)
        }
        // Stuck is a minute without a blow landed, a foe, a door or a prize changing, or five minutes in one place.
        let life = g.enemies.reduce(0) { $0 + $1.hp }
        let things = g.enemies.count * 1000 + g.pendingSpawns * 100 + g.pickups.count * 2 + (g.doorsOpen ? 1 : 0)
        quiet = life < seen.hp - 0.01 || things != seen.things ? 0 : quiet + dt
        seen = (life, things)
        if quiet > 60 || clock > CGFloat(300 * (stuck + 1)) {
            if clock > CGFloat(300 * (stuck + 1)) { stuck += 1 }
            quiet = 0
            let who = g.enemies.map { "\($0.kind)@\(Int($0.position.x)),\(Int($0.position.y)) hp \(Int($0.hp))" }.joined(separator: " ")
            NSLog("CHECK play STUCK %@ knight %d,%d goal %d,%d doors %d pending %d %@", place, Int(p.position.x), Int(p.position.y), Int(goal.x), Int(goal.y), g.doorsOpen ? 1 : 0, g.pendingSpawns, who)
            p.position = room.resolve(goal, p.radius)
        }
        let reach = g.reachNow
        let far = near.map { $0.position.distance(to: p.position) - $0.radius } ?? 999
        if think <= 0 {
            think = 0.12
            room.computeFlow(to: goal)
            let step = room.steer(from: p.position, to: goal, radius: p.radius)
            room.computeFlow(to: p.position)
            var way = (step - p.position).normalized
            if near != nil && far < reach * 0.55 { way = .zero }
            g.controls.move = way == .zero ? .zero : isoProject(way).normalized
        }
        if near != nil {
            if far < reach { g.controls.buffer[.attack] = 0.15 }
            if far < reach && p.specialCD <= 0 { g.controls.buffer[.special] = 0.15 }
            if far < 260 && p.castCharges > 0 && chance(0.02) { g.controls.buffer[.cast] = 0.15 }
            if far < 160 && chance(0.012) { g.controls.buffer[.dash] = 0.15 }
        }
    }
}

extension GameScene {
    var reachNow: CGFloat { runData.arms.combo[0].range * 0.85 }
}
