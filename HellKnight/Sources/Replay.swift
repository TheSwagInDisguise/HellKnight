import SpriteKit
import UIKit

// Reasons to go down again: a shared seed each day, goals to chase, chambers with a task, and descents past the last throne.

// MARK: - Fate

/// The chance that shapes a run: halls, foes, doors and offers. In a Daily Descent it is seeded per chamber,
/// so everyone who plays that day meets the same ones. Fights and effects keep using plain randomness.
struct Fate: RandomNumberGenerator {
    static var dice = Fate()
    private var seeded: SeededRNG?

    mutating func next() -> UInt64 {
        if let v = seeded?.next() { return v }
        var g = SystemRandomNumberGenerator()
        return g.next()
    }

    static func begin(_ run: RunState) {
        dice.seeded = run.daily > 0 ? SeededRNG(seed: UInt64(run.daily) &* 1000 &+ UInt64(run.lap * 100 + run.depth * 10 + run.room)) : nil
    }

    static func chance(_ p: CGFloat) -> Bool { CGFloat.random(in: 0..<1, using: &dice) < p }
    static func rnd(_ a: CGFloat, _ b: CGFloat) -> CGFloat { a < b ? CGFloat.random(in: a...b, using: &dice) : a }
}

// MARK: - Daily Descent

/// What one day asks of everyone: a weapon (owned or not), two vows and a relic to start with.
struct Trial {
    let day: Int
    let weapon: WeaponKind
    let form: Int
    let vows: [Vow: Int]
    let relic: Relic
    let patron: Patron

    static var today: Int { Int((Date().timeIntervalSince1970 + Double(TimeZone.current.secondsFromGMT())) / 86400) }

    static func on(_ day: Int) -> Trial {
        var g = SeededRNG(seed: UInt64(day) &* 7919)
        let w = WeaponKind.allCases.randomElement(using: &g) ?? .blade
        let f = Int.random(in: 0..<w.forms.count, using: &g)
        var v: [Vow: Int] = [:]
        for one in Vow.allCases.shuffled(using: &g).prefix(2) { v[one] = 1 }
        let r = Relic.starters.randomElement(using: &g) ?? .moss
        return Trial(day: day, weapon: w, form: f, vows: v, relic: r, patron: Patron.allCases.randomElement(using: &g) ?? .pyre)
    }

    var heat: Int { vows.reduce(0) { $0 + $1.value * $1.key.heatPerRank } }

    func start() -> RunState {
        let r = RunState(weapon: weapon, trial: self)
        r.addRelic(relic)
        return r
    }
}

/// The player's standing in the Daily Descent.
struct DailyBook: Codable {
    var day = 0
    var best = 0
    var tries = 0
    var streak = 0
    /// Best score of any day.
    var top = 0

    mutating func enter(_ run: RunState, won: Bool) {
        guard run.daily >= day else { return }
        if run.daily != day {
            streak = run.daily == day + 1 ? streak + 1 : 1
            day = run.daily
            best = 0
            tries = 0
            Feats.add("daily")
            Feats.top("streak", streak)
        }
        if !run.banked { tries += 1 }
        best = max(best, run.score(won: won))
        top = max(top, best)
    }
}

extension RunState {
    /// Depth first, then kills and clean chambers, then speed.
    func score(won: Bool) -> Int {
        var s = (lap * 21 + depth * 7 + min(room, 6)) * 100 + kills * 10 + flawless * 50
        if won || banked { s += 2000 + max(0, 1800 - Int(escapeTime > 0 ? escapeTime : time)) }
        return s
    }

    /// Past the last throne lies the first gate again, and everything behind it has grown.
    func deeper() {
        banked = true
        // `souls` holds only what is still to be paid in, or the end of the next descent would pay these twice.
        paid = soulsEarned
        souls = 0
        lap += 1
        depth = 0
        room = 0
        hp = min(maxHp, hp + maxHp * 0.5)
        enemyHpMult *= lap == 1 ? 2.4 : 1.7
        enemyDmgMult *= 1.3
        enemySpeedMult *= 1.05
        hordeBonus += 1
        eliteBonus += 0.1
        nextReward = .boon(Patron.allCases.randomElement(using: &Fate.dice) ?? .pyre)
        Feats.top("lap", lap)
    }
}

// MARK: - Feats

struct Feat {
    let id: String
    let title: String
    let desc: String
    let key: String
    let goal: Int
    let souls: Int

    static let all: [Feat] = [
        Feat(id: "first", title: "First Blood", desc: "Slay 50 foes", key: "kills", goal: 50, souls: 15),
        Feat(id: "reaper", title: "Reaper", desc: "Slay 500 foes", key: "kills", goal: 500, souls: 40),
        Feat(id: "legion", title: "Alone Against Legion", desc: "Slay 3000 foes", key: "kills", goal: 3000, souls: 120),
        Feat(id: "champ", title: "Champion's Bane", desc: "Fell 3 champions", key: "champions", goal: 3, souls: 25),
        Feat(id: "champs", title: "No Equal", desc: "Fell 15 champions", key: "champions", goal: 15, souls: 80),
        Feat(id: "gorrath", title: "Cold Furnace", desc: "Defeat the guardian of the Cinder Halls", key: "boss0", goal: 1, souls: 25),
        Feat(id: "vexis", title: "Last Rites", desc: "Defeat the guardian of the Ossuary", key: "boss1", goal: 1, souls: 40),
        Feat(id: "escape", title: "Out of the Pit", desc: "Escape the Abyss", key: "wins", goal: 1, souls: 80),
        Feat(id: "escape5", title: "Old Friends", desc: "Escape the Abyss 5 times", key: "wins", goal: 5, souls: 150),
        Feat(id: "blade", title: "Master of the Blade", desc: "Escape with a sword", key: "win.w0", goal: 1, souls: 50),
        Feat(id: "pike", title: "Master of the Pike", desc: "Escape with a pike", key: "win.w1", goal: 1, souls: 50),
        Feat(id: "fists", title: "Master of the Fists", desc: "Escape with gauntlets", key: "win.w2", goal: 1, souls: 50),
        Feat(id: "swift", title: "Swift Descent", desc: "Escape in under 15 minutes", key: "fast", goal: 1, souls: 100),
        Feat(id: "heat3", title: "Oathbound", desc: "Escape with 3 Heat or more", key: "heat", goal: 3, souls: 80),
        Feat(id: "heat8", title: "Self-Damned", desc: "Escape with 8 Heat or more", key: "heat", goal: 8, souls: 200),
        Feat(id: "clean", title: "Untouched", desc: "Clear 5 chambers without being hit", key: "flawless", goal: 5, souls: 30),
        Feat(id: "clean50", title: "Ghost in Armour", desc: "Clear 50 chambers without being hit", key: "flawless", goal: 50, souls: 120),
        Feat(id: "cleanboss", title: "Not a Scratch", desc: "Defeat a guardian without being hit", key: "cleanboss", goal: 1, souls: 150),
        Feat(id: "united", title: "United Front", desc: "Take 3 joint boons", key: "duos", goal: 3, souls: 40),
        Feat(id: "hoard", title: "Reliquary", desc: "Carry 6 relics in one run", key: "relics", goal: 6, souls: 60),
        Feat(id: "hold", title: "Stand Your Ground", desc: "Hold out in 5 chambers", key: "hold", goal: 5, souls: 40),
        Feat(id: "seals", title: "Seal Breaker", desc: "Shatter 12 bone seals", key: "seals", goal: 12, souls: 40),
        Feat(id: "daily", title: "Day's Work", desc: "Enter 3 Daily Descents", key: "daily", goal: 3, souls: 40),
        Feat(id: "streak", title: "Creature of Habit", desc: "Daily Descent 5 days in a row", key: "streak", goal: 5, souls: 100),
        Feat(id: "deeper", title: "Deeper Still", desc: "Begin a second descent after escaping", key: "lap", goal: 1, souls: 60),
        Feat(id: "deepest", title: "No Bottom", desc: "Begin a fourth descent in one run", key: "lap", goal: 3, souls: 250),
    ]

    /// The relic this feat adds to the ones that can be found.
    var relic: Relic? { Relic.earned.first { $0.value == id }?.key }
}

/// Counts what the player does, and hands out feats the moment they are earned.
enum Feats {
    /// Set by the game scene while it is on screen.
    static var announce: ((Feat) -> Void)?

    static func count(_ key: String) -> Int { Meta.shared.data.tally[key] ?? 0 }
    static func has(_ id: String) -> Bool { Meta.shared.data.feats.contains(id) }

    static func add(_ key: String, _ n: Int = 1) { set(key, count(key) + n) }
    static func top(_ key: String, _ value: Int) { if value > count(key) { set(key, value) } }

    private static func set(_ key: String, _ v: Int) {
        guard ShotMode.name == nil else { return }
        Meta.shared.data.tally[key] = v
        for f in Feat.all where f.key == key && v >= f.goal && !has(f.id) {
            Meta.shared.data.feats.append(f.id)
            Meta.shared.data.souls += f.souls
            Meta.shared.save()
            announce?(f)
        }
    }
}

extension Relic {
    /// Found only once the named feat is done.
    static let earned: [Relic: String] = [.thorns: "champ", .banner: "clean", .soulUrn: "reaper", .knell: "escape"]
    static let starters: [Relic] = [.bloodstone, .hourglass, .ironSkull, .purse, .die, .lantern, .moss, .feather, .fang, .wardstone, .coal, .spurs]
    var isOpen: Bool { Relic.earned[self].map { Feats.has($0) } ?? true }
}

// MARK: - Chambers with a task

enum Errand { case none, hold, seals }

/// A pillar of bones that keeps calling foes until it is broken. It never moves or strikes.
final class Totem: Enemy {
    private var home: CGPoint?

    init(depth: Int) {
        super.init(kind: .totem, depth: depth, texture: Tex.pillar(depth), spriteSize: CGSize(width: 50, height: 104), radius: 24, hp: 85, speed: 0)
        knockResist = 0
        timer = rnd(3.0, 5.0)
        deathColor = Palette.of(depth).accent
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func think(_ dt: CGFloat, game: GameScene) {
        timer -= dt
        guard timer <= 0 else { return }
        timer = max(3.2, 5.5 - 0.6 * CGFloat(depth))
        guard game.crowd < 4 + depth else { return }
        let at = game.room.resolve(position + CGPoint(angle: rnd(0, 2 * .pi), length: 90), 24)
        game.shockwave(at: position, radius: 70, color: deathColor)
        game.spawnEnemy(game.smallFoe(), at: at)
    }

    override func update(_ dt: CGFloat, game: GameScene) {
        let h = home ?? position
        home = h
        super.update(dt, game: game)
        position = h
    }
}

extension GameScene {
    /// Foes standing or on their way, seals not counted.
    var crowd: Int { enemies.filter { $0.alive && !($0 is Totem) }.count + pendingSpawns }

    func smallFoe() -> EnemyKind {
        let pool = [[EnemyKind.imp, .imp, .archer, .wisp], [.imp, .archer, .wisp, .crawler], [.imp, .archer, .wisp, .stalker]][min(runData.depth, 2)]
        return pool.randomElement() ?? .imp
    }

    func pickTask() -> Errand {
        if let s = shot { return s == "hold" ? .hold : (s == "seals" ? .seals : .none) }
        guard runData.roomType == .combat, !runData.isEliteRoom, !runData.isChampionRoom,
              runData.depth + runData.lap > 0 || runData.room >= 1, Fate.chance(0.34) else { return .none }
        return Fate.chance(0.5) ? .hold : .seals
    }

    /// Sets the chamber's task going, when it has one, on top of a single opening wave.
    func startTask() {
        switch task {
        case .none:
            return
        case .hold:
            holdLeft = 30 + 4 * CGFloat(runData.depth)
            holdNext = 3
            waves = Array(waves.prefix(1))
        case .seals:
            waves = Array(waves.prefix(1))
            var put: [CGPoint] = []
            for _ in 0..<3 {
                var best = room.startPoint
                var far: CGFloat = -1
                for _ in 0..<14 {
                    let p = room.randomOpenPoint(margin: 60, avoid: player.position, minDist: 220)
                    let d = put.map { $0.distance(to: p) }.min() ?? 400
                    if d > far { far = d; best = p }
                }
                put.append(best)
                spawnEnemy(.totem, at: best)
            }
        }
    }

    func updateTask(_ dt: CGFloat) {
        guard task != .none, combatStarted, !roomCleared else {
            hud.objective.isHidden = true
            return
        }
        hud.objective.isHidden = false
        switch task {
        case .none:
            break
        case .hold:
            holdLeft -= dt
            hud.objective.text = "HOLD OUT   \(max(0, Int(holdLeft.rounded(.up))))"
            holdNext -= dt
            if holdLeft > 2, holdNext <= 0, crowd < 4 + runData.depth + min(2, runData.lap) {
                holdNext = max(1.1, 2.4 - 0.3 * CGFloat(runData.depth))
                spawnEnemy(smallFoe(), at: room.randomOpenPoint(margin: 40, avoid: player.position, minDist: 240))
            }
            if holdLeft <= 0 {
                task = .none
                waves = []
                burnAway()
                Feats.add("hold")
                taskReward()
            }
        case .seals:
            let left = enemies.filter { $0 is Totem && $0.alive }.count
            hud.objective.text = left == 0 ? "" : "BREAK THE SEALS   \(left)"
        }
    }

    func sealBroken() {
        Feats.add("seals")
        addShake(7)
        guard task == .seals, !enemies.contains(where: { $0 is Totem && $0.alive }) else { return }
        task = .none
        waves = []
        burnAway()
        taskReward()
    }

    /// What is left of the garrison goes when the thing that called it does.
    private func burnAway() {
        hud.objective.isHidden = true
        for e in enemies where e.alive && !e.isLarge && !(e is Totem) { killEnemy(e) }
        for pr in projectiles where pr.hostile { pr.dead = true }
        shockwave(at: player.position, radius: 260, color: Palette.of(runData.depth).accent)
        abortSpawns = true
    }

    private func taskReward() {
        let g = runData.goldGain(25 + 15 * runData.depth), s = 4 + 2 * runData.depth
        runData.gold += g
        runData.souls += s
        floatText("+\(g) Gold  +\(s) Souls", at: player.position, height: 110, color: Ink.gold, size: 17)
    }

    /// Clean chambers are worth something every time, not only for the feat.
    func rewardFlawless() {
        guard roomHits == 0 else { return }
        runData.flawless += 1
        let g = runData.goldGain(10 + 5 * runData.depth)
        runData.gold += g
        floatText("UNTOUCHED  +\(g)", at: player.position, height: 130, color: UIColor(hex: 0xfff0b0), size: 16)
        if runData.hasRelic(.banner) { runData.damageMult *= 1.03 }
        Feats.add("flawless")
        if runData.roomType == .boss { Feats.add("cleanboss") }
    }
}

// MARK: - Sanctum pages

extension SanctumScene {
    private func sheet(_ T: CGFloat, _ B: CGFloat, _ wide: CGFloat) -> (w: CGFloat, h: CGFloat, y: CGFloat) {
        let pw = min(wide, size.width - 60), ph = T - B - 30, cy = B + ph / 2
        let panel = SKSpriteNode(texture: Tex.panel(pw, ph, fillAlpha: 0.88), size: CGSize(width: pw + 8, height: ph + 8))
        panel.position = CGPoint(x: 0, y: cy)
        panel.zPosition = 5
        addChild(panel)
        return (pw, ph, cy)
    }

    private func put(_ text: String, _ x: CGFloat, _ y: CGFloat, _ fs: CGFloat, _ c: UIColor, _ font: String, _ al: SKLabelHorizontalAlignmentMode = .left) {
        let l = makeLabel(text, size: fs, color: c, font: font, align: al)
        l.position = CGPoint(x: x, y: y)
        l.zPosition = 10
        addChild(l)
    }

    private func press(_ text: String, _ w: CGFloat, _ x: CGFloat, _ y: CGFloat, accent: UIColor? = nil, _ act: @escaping () -> Void) {
        let b = Button(text, size: CGSize(width: w, height: 38), accent: accent, fontSize: 14, onTap: act)
        b.position = CGPoint(x: x, y: y)
        b.zPosition = 10
        addChild(b)
    }

    func buildFeats(T: CGFloat, B: CGFloat) {
        let (pw, ph, cy) = sheet(T, B, 760)
        let done = Meta.shared.data.feats.count
        put("FEATS   \(done) / \(Feat.all.count)", 0, cy + ph / 2 - 20, 14, Ink.gold, Font.heavy, .center)
        let top = cy + ph / 2 - 36, foot = B + 52
        let rows = max(3, Int((top - foot) / 40))
        let per = rows * 2, pages = (Feat.all.count + per - 1) / per
        page = min(max(0, page), pages - 1)
        let rowH = (top - foot) / CGFloat(rows), colW = (pw - 60) / 2
        // Unfinished ones first, nearest to done at the top.
        let order = Feat.all.sorted { a, b in
            let da = Feats.has(a.id), db = Feats.has(b.id)
            if da != db { return !da }
            return Double(Feats.count(a.key)) / Double(a.goal) > Double(Feats.count(b.key)) / Double(b.goal)
        }
        for (i, f) in order.dropFirst(page * per).prefix(per).enumerated() {
            let got = Feats.has(f.id)
            let x = i % 2 == 0 ? -colW - 10 : 10, y = top - rowH * (CGFloat(i / 2) + 0.5)
            let gem = SKSpriteNode(texture: Tex.gem(got ? 0xffc040 : 0x3a3448), size: CGSize(width: 13, height: 13))
            gem.position = CGPoint(x: x + 8, y: y)
            gem.zPosition = 10
            addChild(gem)
            put(f.title, x + 22, y + 7, 13, got ? Ink.gold : Ink.bone, Font.bold)
            put(f.desc + (f.relic.map { " · relic: \($0.name)" } ?? ""), x + 22, y - 9, 10.5, Ink.boneDark, Font.medium)
            put(got ? "DONE" : "\(min(f.goal, Feats.count(f.key)))/\(f.goal)", x + colW - 4, y + 7, 11, got ? Ink.gold : Ink.bone, Font.heavy, .right)
            if !got { put("\(f.souls) shards", x + colW - 4, y - 9, 10, UIColor(hex: 0xc2aaff), Font.medium, .right) }
        }
        press("Done", 150, 0, B + 26, accent: Ink.blood) { [weak self] in self?.open(.none) }
        if pages > 1 {
            press("Next \(page + 1)/\(pages)", 130, pw / 2 - 85, B + 26) { [weak self] in
                self?.page = ((self?.page ?? 0) + 1) % pages
                self?.build()
            }
        }
    }

    func buildDaily(T: CGFloat, B: CGFloat) {
        let (pw, ph, cy) = sheet(T, B, 620)
        let t = Trial.on(Trial.today)
        let book = Meta.shared.data.daily
        let fresh = book.day != t.day
        var y = cy + ph / 2 - 22
        put("DAILY DESCENT", 0, y, 16, UIColor(hex: 0xffb060), Font.title, .center)
        y -= 22
        put("The same halls, foes and offers for everyone, all day long.", 0, y, 12, Ink.boneDark, Font.medium, .center)
        let left = -pw / 2 + 30
        y -= 30
        func row(_ name: String, _ value: String, _ note: String, _ c: UIColor) {
            put(name, left, y, 10, Ink.boneDark, Font.bold)
            put(value, left + 90, y, 14, c, Font.bold)
            if !note.isEmpty { put(note, pw / 2 - 30, y, 11, Ink.boneDark, Font.medium, .right) }
            y -= 25
        }
        row("WEAPON", t.weapon.form(t.form).name, Meta.shared.owns(t.weapon, t.form) ? "" : "lent for the day", Ink.bone)
        row("RELIC", t.relic.name, "", t.relic.color)
        for v in Vow.allCases where t.vows[v] != nil { row("VOW", v.title, v.effect.replacingOccurrences(of: " per rank", with: ""), UIColor(hex: 0xff9a60)) }
        y -= 4
        put(fresh ? "Not entered today" : "Best today \(book.best)   ·   Tries \(book.tries)", 0, y, 13, Ink.bone, Font.heavy, .center)
        y -= 20
        let going = book.day >= t.day - 1 ? book.streak : 0
        put("Best ever \(book.top)   ·   Days in a row \(going)", 0, y, 12, Ink.boneDark, Font.medium, .center)
        let saved = RunStore.load()
        press("Back", 120, -100, B + 26) { [weak self] in self?.open(.none) }
        press(saved != nil && sureDaily ? "End old run?" : "Begin", 180, 70, B + 26, accent: Ink.blood) { [weak self] in
            guard let self = self else { return }
            if let old = saved {
                guard self.sureDaily else {
                    self.sureDaily = true
                    self.build()
                    return
                }
                old.end(won: false)
            }
            self.startRun(t.start())
        }
    }
}
