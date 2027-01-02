import UIKit

// MARK: - Patrons (the infernal powers that grant boons)

enum Patron: Int, CaseIterable, Codable {
    case pyre, rime, tempest, sanguine, umbral

    var name: String {
        switch self {
        case .pyre: return "Ignar, Lord of Pyres"
        case .rime: return "Sereth, the Frozen Widow"
        case .tempest: return "Kharos, the Storm Herald"
        case .sanguine: return "Mother Vey, the Blood Saint"
        case .umbral: return "Ombrae, the Veiled One"
        }
    }

    var short: String { ["Ignar", "Sereth", "Kharos", "Vey", "Ombrae"][rawValue] }

    var color: UIColor {
        switch self {
        case .pyre: return UIColor(hex: 0xff7a1a)
        case .rime: return UIColor(hex: 0x6fd6ff)
        case .tempest: return UIColor(hex: 0xffe14a)
        case .sanguine: return UIColor(hex: 0xff2a4a)
        case .umbral: return UIColor(hex: 0xb070ff)
        }
    }
}

enum Slot: Int, CaseIterable, Codable {
    case attack, special, cast, dash
    var name: String { ["Attack", "Special", "Cast", "Dash"][rawValue] }
}

enum Rarity: Int, Codable {
    case common, rare, epic, legendary

    var mult: CGFloat {
        let m: [CGFloat] = [1.0, 1.5, 2.0, 2.6]
        return m[rawValue]
    }
    var name: String { ["Common", "Rare", "Epic", "Legendary"][rawValue] }
    var color: UIColor {
        switch self {
        case .common: return UIColor(hex: 0xe8e0d0)
        case .rare: return UIColor(hex: 0x4aa3ff)
        case .epic: return UIColor(hex: 0xc060ff)
        case .legendary: return UIColor(hex: 0xffb020)
        }
    }

    static func roll(luck: CGFloat) -> Rarity {
        let r = Fate.rnd(0, 1)
        if r < 0.03 + luck * 0.5 { return .legendary }
        if r < 0.12 + luck * 1.5 { return .epic }
        if r < 0.36 + luck * 2 { return .rare }
        return .common
    }
}

enum Passive: Int, CaseIterable, Codable {
    case kindling, immolation, permafrost, glacialArmor, overcharge, stormStep, vitality, bloodPact, assassin, evasion

    var patron: Patron { Patron(rawValue: rawValue / 2) ?? .pyre }

    var name: String {
        ["Kindling", "Immolation", "Permafrost", "Glacial Armor", "Overcharge",
         "Storm Step", "Vitality", "Blood Pact", "Assassin's Mark", "Evasion"][rawValue]
    }

    func desc(_ m: CGFloat) -> String {
        switch self {
        case .kindling: return "Burn deals +\(pct(0.5 * m)) damage."
        case .immolation: return "Foes slain while Burning explode for \(num(20 * m)) damage."
        case .permafrost: return "Chill slows \(pct(0.1 * m)) more and lasts \(num(m))s longer."
        case .glacialArmor: return "Take \(pct(min(0.5, 0.1 * m))) less damage from all sources."
        case .overcharge: return "Shock arcs to 1 more foe and deals +\(pct(0.5 * m)) damage."
        case .stormStep: return "Dashing calls lightning on up to 3 nearby foes for \(num(14 * m)) damage."
        case .vitality: return "+\(num(20 * m)) max health (also heals that much)."
        case .bloodPact: return "Slaying a foe restores \(num(2 * m)) health."
        case .assassin: return "Critical hits deal an extra +\(String(format: "%.1f", m))x damage."
        case .evasion: return "\(pct(0.1 * m)) chance to dodge any damage."
        }
    }
}

/// Boons two patrons grant together, once you carry something from both.
enum Duo: Int, CaseIterable, Codable {
    case steam, wildfire, boiling, blackFlame, hail, coldBlood, shatter, thunderHeart, nightStorm, redShadow

    var pair: [Patron] {
        switch self {
        case .steam: return [.pyre, .rime]
        case .wildfire: return [.pyre, .tempest]
        case .boiling: return [.pyre, .sanguine]
        case .blackFlame: return [.pyre, .umbral]
        case .hail: return [.rime, .tempest]
        case .coldBlood: return [.rime, .sanguine]
        case .shatter: return [.rime, .umbral]
        case .thunderHeart: return [.tempest, .sanguine]
        case .nightStorm: return [.tempest, .umbral]
        case .redShadow: return [.sanguine, .umbral]
        }
    }

    var name: String {
        ["Scalding Mist", "Wildfire", "Boiling Blood", "Black Flame", "Hailstorm",
         "Cold Blood", "Shatter", "Thunder Heart", "Night Storm", "Red Shadow"][rawValue]
    }

    var desc: String {
        switch self {
        case .steam: return "Striking a foe that is both Burning and Chilled bursts it in steam for 25 damage to everything near."
        case .wildfire: return "Your Shock lightning also sets every foe it touches Burning."
        case .boiling: return "Burning foes take +30% damage from everything you do."
        case .blackFlame: return "Burn can Critically hit: one tick in four deals triple damage."
        case .hail: return "Each cast calls lightning down on every Chilled foe for 25 damage."
        case .coldBlood: return "Slaying a Chilled foe restores 4 health."
        case .shatter: return "Striking a Chilled foe below 20% health kills it outright. Guardians and champions resist."
        case .thunderHeart: return "When you are hurt, lightning answers every foe nearby for 40 damage."
        case .nightStorm: return "After a dash, your next strike within 2 seconds always Critically hits."
        case .redShadow: return "Every Critical hit restores 3 health."
        }
    }

    var color: UIColor { UIColor(hex: 0x7dffc8) }
}

struct Boon: Codable {
    enum Kind: Codable {
        case slot(Slot, Patron)
        case passive(Passive)
        case duo(Duo)
    }

    let kind: Kind
    var rarity: Rarity

    static let slotNames: [[String]] = [
        ["Searing Strike", "Blazing Flourish", "Ember Bolt", "Cinder Step"],
        ["Frostbite Strike", "Glacial Flourish", "Rime Shard", "Frozen Step"],
        ["Thunder Strike", "Storm Flourish", "Arc Bolt", "Lightning Step"],
        ["Crimson Strike", "Hemorrhage Flourish", "Blood Bolt", "Vital Step"],
        ["Shadow Strike", "Veiled Flourish", "Night Bolt", "Phantom Step"],
    ]

    var patron: Patron {
        switch kind {
        case .slot(_, let p): return p
        case .passive(let pa): return pa.patron
        case .duo(let d): return d.pair[0]
        }
    }

    var title: String {
        switch kind {
        case .slot(let s, let p): return Boon.slotNames[p.rawValue][s.rawValue]
        case .passive(let pa): return pa.name
        case .duo(let d): return d.name
        }
    }

    var slotName: String {
        switch kind {
        case .slot(let s, _): return s.name
        case .passive: return "Blessing"
        case .duo(let d): return d.pair.map { $0.short }.joined(separator: " & ")
        }
    }

    var desc: String {
        let m = rarity.mult
        switch kind {
        case .passive(let pa):
            return pa.desc(m)
        case .duo(let d):
            return d.desc
        case .slot(let s, let p):
            let who = s == .dash ? "Your Dash ends in a burst (\(num(15 * m)) dmg) that" : "Your \(s.name)"
            switch p {
            case .pyre:
                return "\(who) inflicts Burn: \(num(5 * m)) damage per second for 3s. +\(pct(0.1 * m)) damage."
            case .rime:
                return "\(who) inflicts Chill, slowing foes \(pct(0.3 + 0.05 * m)) for 3s. +\(pct(0.1 * m)) damage."
            case .tempest:
                return "\(who) unleashes Shock: lightning arcs to 2 nearby foes for \(num(8 * m)) damage."
            case .sanguine:
                return "\(who) deals +\(pct(0.2 * m)) damage and heals you \(num(1.5 * m)) health when it hits."
            case .umbral:
                return "\(who) has a \(pct(0.12 * m)) chance to Critically hit for 3x damage."
            }
        }
    }
}

// MARK: - Rewards

enum Reward: Equatable, Codable {
    case boon(Patron), heart, gold, souls, anvil, heal, shop, boss, elite, rest, altar, relic

    var title: String {
        switch self {
        case .boon(let p): return "Boon of \(p.short)"
        case .heart: return "Infernal Heart"
        case .gold: return "Hellgold"
        case .souls: return "Soul Shards"
        case .anvil: return "Hellforge Anvil"
        case .heal: return "Blood Draught"
        case .shop: return "Ash Merchant"
        case .boss: return "Guardian's Lair"
        case .elite: return "Elite Chamber"
        case .rest: return "Rest Shrine"
        case .altar: return "Cursed Altar"
        case .relic: return "Relic"
        }
    }

    var color: UIColor {
        switch self {
        case .boon(let p): return p.color
        case .heart: return UIColor(hex: 0xff3050)
        case .gold: return UIColor(hex: 0xf0c040)
        case .souls: return UIColor(hex: 0x9a7cff)
        case .anvil: return UIColor(hex: 0xffa040)
        case .heal: return UIColor(hex: 0xff4060)
        case .shop: return UIColor(hex: 0xf0c040)
        case .boss: return UIColor(hex: 0xff2020)
        case .elite: return UIColor(hex: 0xffc040)
        case .rest: return UIColor(hex: 0x7ad8ff)
        case .altar: return UIColor(hex: 0xc070ff)
        case .relic: return UIColor(hex: 0xffd070)
        }
    }
}

// MARK: - Weapons

struct Swing {
    let damage: CGFloat
    let range: CGFloat
    let arc: CGFloat   // degrees
    let time: CGFloat
    let lunge: CGFloat
    let knock: CGFloat
}

enum SpecialKind { case spin, hurl, slam }

/// A version of a weapon. The first of each is free; the others are bought once with Soul Shards.
struct WeaponForm {
    let name: String
    let blurb: String
    let cost: Int
    let combo: [Swing]
    let special: SpecialKind
    let specialDamage: CGFloat
    let specialCooldown: CGFloat
    /// Reach of a spin or slam.
    var specialRange: CGFloat = 0
    /// Pikes thrown at once.
    var thrown = 1
    /// Health restored by each attack that connects.
    var leech: CGFloat = 0
    /// A slam that draws foes in rather than hurling them away.
    var pulls = false
    /// A slam followed by a second, wider ring.
    var echoes = false
    /// Colour of the weapon's fire, for every form but the first.
    var glow: UIColor?
}

enum WeaponKind: Int, CaseIterable, Codable {
    case blade, pike, fists

    var name: String { ["Cinderblade", "Hellpike", "Doomfists"][rawValue] }

    var sound: Sfx {
        switch self {
        case .blade: return .swing
        case .pike: return .swingPike
        case .fists: return .swingFist
        }
    }

    var blurb: String {
        switch self {
        case .blade: return "Balanced sweeping slashes with a heavy third strike. Special: Whirling Inferno, a spinning strike around you."
        case .pike: return "Long piercing thrusts that keep foes at bay. Special: Hurl, throw a pike that pierces every foe in its path."
        case .fists: return "A blinding flurry of blows. Special: Cataclysm, a ground slam that hurls foes away."
        }
    }

    var combo: [Swing] {
        switch self {
        case .blade:
            return [Swing(damage: 20, range: 105, arc: 130, time: 0.28, lunge: 14, knock: 40),
                    Swing(damage: 22, range: 105, arc: 130, time: 0.28, lunge: 14, knock: 40),
                    Swing(damage: 42, range: 122, arc: 170, time: 0.46, lunge: 34, knock: 150)]
        case .pike:
            return [Swing(damage: 19, range: 165, arc: 30, time: 0.3, lunge: 10, knock: 35),
                    Swing(damage: 19, range: 165, arc: 30, time: 0.3, lunge: 10, knock: 35),
                    Swing(damage: 38, range: 200, arc: 40, time: 0.5, lunge: 80, knock: 130)]
        case .fists:
            return [Swing(damage: 11, range: 72, arc: 80, time: 0.15, lunge: 10, knock: 15),
                    Swing(damage: 11, range: 72, arc: 80, time: 0.15, lunge: 10, knock: 15),
                    Swing(damage: 12, range: 72, arc: 80, time: 0.15, lunge: 10, knock: 15),
                    Swing(damage: 13, range: 72, arc: 80, time: 0.15, lunge: 10, knock: 15),
                    Swing(damage: 30, range: 90, arc: 110, time: 0.36, lunge: 28, knock: 170)]
        }
    }

    static let forms: [[WeaponForm]] = [
        [
            WeaponForm(name: "Cinderblade", blurb: WeaponKind.blade.blurb, cost: 0, combo: WeaponKind.blade.combo,
                       special: .spin, specialDamage: 38, specialCooldown: 1.1, specialRange: 140),
            WeaponForm(name: "Gravecleaver", blurb: "Slow and dreadful. Every swing is wider and hits far harder, and the spinning strike reaches further.", cost: 80,
                       combo: [Swing(damage: 32, range: 118, arc: 150, time: 0.42, lunge: 16, knock: 80),
                               Swing(damage: 35, range: 118, arc: 150, time: 0.42, lunge: 16, knock: 80),
                               Swing(damage: 68, range: 138, arc: 190, time: 0.66, lunge: 40, knock: 220)],
                       special: .spin, specialDamage: 55, specialCooldown: 1.7, specialRange: 178, glow: UIColor(hex: 0x7dff5a)),
            WeaponForm(name: "Thirstblade", blurb: "Quick, light cuts that drink. Each swing that connects restores 1 health.", cost: 160,
                       combo: [Swing(damage: 14, range: 100, arc: 120, time: 0.22, lunge: 14, knock: 25),
                               Swing(damage: 15, range: 100, arc: 120, time: 0.22, lunge: 14, knock: 25),
                               Swing(damage: 29, range: 116, arc: 160, time: 0.36, lunge: 34, knock: 110)],
                       special: .spin, specialDamage: 30, specialCooldown: 0.9, specialRange: 135, leech: 1, glow: UIColor(hex: 0xff1030)),
        ],
        [
            WeaponForm(name: "Hellpike", blurb: WeaponKind.pike.blurb, cost: 0, combo: WeaponKind.pike.combo,
                       special: .hurl, specialDamage: 45, specialCooldown: 1.0),
            WeaponForm(name: "Trident of Kharn", blurb: "Lighter thrusts, but Hurl looses three pikes at once in a fan.", cost: 80,
                       combo: [Swing(damage: 16, range: 160, arc: 30, time: 0.28, lunge: 10, knock: 30),
                               Swing(damage: 16, range: 160, arc: 30, time: 0.28, lunge: 10, knock: 30),
                               Swing(damage: 33, range: 195, arc: 40, time: 0.46, lunge: 80, knock: 120)],
                       special: .hurl, specialDamage: 27, specialCooldown: 1.2, thrown: 3, glow: UIColor(hex: 0x50b8ff)),
            WeaponForm(name: "Reaper's Glaive", blurb: "Trades the long thrust for great sweeping cuts. Special: a spinning reap around you.", cost: 160,
                       combo: [Swing(damage: 20, range: 138, arc: 120, time: 0.34, lunge: 12, knock: 45),
                               Swing(damage: 20, range: 138, arc: 120, time: 0.34, lunge: 12, knock: 45),
                               Swing(damage: 40, range: 158, arc: 200, time: 0.54, lunge: 30, knock: 150)],
                       special: .spin, specialDamage: 40, specialCooldown: 1.2, specialRange: 165, glow: UIColor(hex: 0x9a70ff)),
        ],
        [
            WeaponForm(name: "Doomfists", blurb: WeaponKind.fists.blurb, cost: 0, combo: WeaponKind.fists.combo,
                       special: .slam, specialDamage: 50, specialCooldown: 1.6, specialRange: 160),
            WeaponForm(name: "Quakehands", blurb: "Heavier blows. The ground slam is answered by a second, wider shock.", cost: 80,
                       combo: [Swing(damage: 16, range: 74, arc: 85, time: 0.21, lunge: 10, knock: 30),
                               Swing(damage: 16, range: 74, arc: 85, time: 0.21, lunge: 10, knock: 30),
                               Swing(damage: 40, range: 98, arc: 130, time: 0.42, lunge: 30, knock: 210)],
                       special: .slam, specialDamage: 38, specialCooldown: 1.8, specialRange: 140, echoes: true, glow: UIColor(hex: 0xffb020)),
            WeaponForm(name: "Voidgrasp", blurb: "Longer reach, and the slam drags every foe in to you instead of throwing them clear.", cost: 160,
                       combo: [Swing(damage: 11, range: 94, arc: 85, time: 0.16, lunge: 8, knock: 5),
                               Swing(damage: 11, range: 94, arc: 85, time: 0.16, lunge: 8, knock: 5),
                               Swing(damage: 12, range: 94, arc: 85, time: 0.16, lunge: 8, knock: 5),
                               Swing(damage: 28, range: 108, arc: 120, time: 0.36, lunge: 20, knock: 120)],
                       special: .slam, specialDamage: 36, specialCooldown: 1.5, specialRange: 230, pulls: true, glow: UIColor(hex: 0xb040ff)),
        ],
    ]

    var forms: [WeaponForm] { WeaponKind.forms[rawValue] }
    func form(_ i: Int) -> WeaponForm { forms[min(max(i, 0), forms.count - 1)] }
}

// MARK: - Meta progression (persists between runs)

enum MetaUpgrade: String, CaseIterable {
    case vigor, might, haste, fleet, ember, fortune, greed, rebirth

    var title: String {
        switch self {
        case .vigor: return "Infernal Vigor"
        case .might: return "Wrathful Might"
        case .haste: return "Ashen Haste"
        case .fleet: return "Wings of Cinder"
        case .ember: return "Ember Reservoir"
        case .fortune: return "Patron's Favor"
        case .greed: return "Tithe of Greed"
        case .rebirth: return "Defiance of Death"
        }
    }

    var maxRank: Int {
        switch self {
        case .vigor, .might: return 5
        case .haste, .fortune, .greed: return 3
        case .fleet, .ember: return 1
        case .rebirth: return 2
        }
    }

    func cost(_ rank: Int) -> Int {
        let base: [Int]
        switch self {
        case .vigor: base = [20, 35, 50, 70, 95]
        case .might: base = [25, 45, 65, 90, 120]
        case .haste: base = [20, 40, 65]
        case .fleet: base = [120]
        case .ember: base = [70]
        case .fortune: base = [30, 60, 100]
        case .greed: base = [15, 30, 50]
        case .rebirth: base = [90, 220]
        }
        return base[min(max(rank, 0), base.count - 1)]
    }

    var effect: String {
        switch self {
        case .vigor: return "+10 max health per rank"
        case .might: return "+5% damage per rank"
        case .haste: return "+5% move speed per rank"
        case .fleet: return "+1 dash charge"
        case .ember: return "+1 cast charge"
        case .fortune: return "Rarer boons per rank"
        case .greed: return "+30 starting gold per rank"
        case .rebirth: return "Revive once per run, per rank"
        }
    }
}

// MARK: - Vows (optional difficulty modifiers that raise Heat and soul rewards)

enum Vow: String, CaseIterable {
    case pain, horde, iron, haste, frailty, fury, scarcity, chosen

    var title: String {
        switch self {
        case .pain: return "Vow of Pain"
        case .horde: return "Vow of the Horde"
        case .iron: return "Vow of Iron"
        case .haste: return "Vow of Haste"
        case .frailty: return "Vow of Frailty"
        case .fury: return "Vow of Fury"
        case .scarcity: return "Vow of Scarcity"
        case .chosen: return "Vow of the Chosen"
        }
    }

    var maxRank: Int {
        switch self {
        case .pain, .horde, .frailty, .chosen: return 2
        case .iron: return 3
        case .haste, .fury, .scarcity: return 1
        }
    }

    var heatPerRank: Int { self == .fury ? 2 : 1 }

    var effect: String {
        switch self {
        case .pain: return "Foes deal +25% damage per rank"
        case .horde: return "More foes in every wave per rank"
        case .iron: return "Foes have +20% health per rank"
        case .haste: return "Foes move 15% faster"
        case .frailty: return "-20 max health per rank"
        case .fury: return "Bosses: +25% health, enrage at 75%"
        case .scarcity: return "Shop prices +40%, no shop healing"
        case .chosen: return "+20% chance of elite foes per rank"
        }
    }
}

/// One finished descent, for the Chronicle.
struct RunRecord: Codable {
    var weapon = 0
    var form = 0
    var depth = 0
    var room = 0
    var won = false
    var time: Double = 0
    var heat = 0
    var kills = 0
    /// Further descents after the escape. Optional so older pages of the Chronicle still open.
    var lap: Int?

    var title: String { (WeaponKind(rawValue: weapon) ?? .blade).form(form).name }

    var fate: String {
        if let l = lap, l > 0 { return "Escaped, fell on descent \(l + 1)" }
        if won { return "Escaped the Abyss" }
        return "Fell in the \(Palette.of(depth).name), " + (room >= 6 ? "to its guardian" : "chamber \(room + 1)")
    }

    static func clock(_ t: Double) -> String { String(format: "%d:%02d", Int(t) / 60, Int(t) % 60) }
}

struct MetaData: Codable {
    var souls: Int = 0
    var ranks: [String: Int] = [:]
    var runs: Int = 0
    var wins: Int = 0
    var bestDepth: Int = 0
    var weapon: Int = 0
    var vows: [String: Int] = [:]
    var bestHeat: Int = 0
    /// Weapon forms bought, as "weapon.form", and the one held for each weapon.
    var forms: [String] = []
    var held: [String: Int] = [:]
    var history: [RunRecord] = []
    /// Fastest escape with each weapon, in seconds.
    var bestTimes: [String: Double] = [:]
    /// How often each voice has been met, and what has already been said.
    var met: [String: Int] = [:]
    var said: [String] = []
    /// Running counts behind the feats, the feats earned, and the Daily Descent.
    var tally: [String: Int] = [:]
    var feats: [String] = []
    var daily = DailyBook()

    init() {}

    // Tolerant decoding so older saves keep working when fields are added.
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        souls = try c.decodeIfPresent(Int.self, forKey: .souls) ?? 0
        ranks = try c.decodeIfPresent([String: Int].self, forKey: .ranks) ?? [:]
        runs = try c.decodeIfPresent(Int.self, forKey: .runs) ?? 0
        wins = try c.decodeIfPresent(Int.self, forKey: .wins) ?? 0
        bestDepth = try c.decodeIfPresent(Int.self, forKey: .bestDepth) ?? 0
        weapon = try c.decodeIfPresent(Int.self, forKey: .weapon) ?? 0
        vows = try c.decodeIfPresent([String: Int].self, forKey: .vows) ?? [:]
        bestHeat = try c.decodeIfPresent(Int.self, forKey: .bestHeat) ?? 0
        forms = try c.decodeIfPresent([String].self, forKey: .forms) ?? []
        held = try c.decodeIfPresent([String: Int].self, forKey: .held) ?? [:]
        history = (try? c.decodeIfPresent([RunRecord].self, forKey: .history)) ?? []
        bestTimes = try c.decodeIfPresent([String: Double].self, forKey: .bestTimes) ?? [:]
        met = try c.decodeIfPresent([String: Int].self, forKey: .met) ?? [:]
        said = try c.decodeIfPresent([String].self, forKey: .said) ?? []
        tally = (try? c.decodeIfPresent([String: Int].self, forKey: .tally)) ?? [:]
        feats = (try? c.decodeIfPresent([String].self, forKey: .feats)) ?? []
        daily = (try? c.decodeIfPresent(DailyBook.self, forKey: .daily)) ?? DailyBook()
        // Escapes made before feats existed still count towards them.
        if tally["wins"] == nil && wins > 0 { tally["wins"] = wins }
    }
}

final class Meta {
    static let shared = Meta()
    private let key = "hellknight.meta.v1"
    var data: MetaData

    private init() {
        if let d = UserDefaults.standard.data(forKey: key),
           let m = try? JSONDecoder().decode(MetaData.self, from: d) {
            data = m
        } else {
            data = MetaData()
        }
    }

    func save() {
        if let d = try? JSONEncoder().encode(data) {
            UserDefaults.standard.set(d, forKey: key)
        }
    }

    func rank(_ u: MetaUpgrade) -> Int { data.ranks[u.rawValue] ?? 0 }

    func vowRank(_ v: Vow) -> Int { min(v.maxRank, max(0, data.vows[v.rawValue] ?? 0)) }

    func setVow(_ v: Vow, _ rank: Int) {
        data.vows[v.rawValue] = min(v.maxRank, max(0, rank))
        save()
    }

    func owns(_ w: WeaponKind, _ i: Int) -> Bool { i == 0 || data.forms.contains("\(w.rawValue).\(i)") }

    func held(_ w: WeaponKind) -> Int {
        let i = data.held["\(w.rawValue)"] ?? 0
        return owns(w, i) ? i : 0
    }

    /// Takes up a form, paying for it first if it isn't yours yet.
    @discardableResult
    func take(_ w: WeaponKind, _ i: Int) -> Bool {
        if !owns(w, i) {
            let c = w.form(i).cost
            guard data.souls >= c else { return false }
            data.souls -= c
            data.forms.append("\(w.rawValue).\(i)")
        }
        data.weapon = w.rawValue
        data.held["\(w.rawValue)"] = i
        save()
        return true
    }

    var heat: Int { Vow.allCases.reduce(0) { $0 + vowRank($1) * $1.heatPerRank } }

    /// Soul Shard multiplier from Heat.
    static func heatMult(_ heat: Int) -> CGFloat { 1 + 0.15 * CGFloat(heat) }

    @discardableResult
    func buy(_ u: MetaUpgrade) -> Bool {
        let r = rank(u)
        guard r < u.maxRank else { return false }
        let c = u.cost(r)
        guard data.souls >= c else { return false }
        data.souls -= c
        data.ranks[u.rawValue] = r + 1
        save()
        return true
    }
}

// MARK: - Run state

enum RoomType { case combat, shop, boss, rest, altar }

// MARK: - Relics (run-long passive items, mostly from Elite chambers)

enum Relic: Int, CaseIterable, Codable {
    case phoenix, bloodstone, hourglass, ironSkull, crown, purse, die, lantern, moss
    case feather, fang, wardstone, bell, gilded, coal, candle, spurs
    case thorns, banner, soulUrn, knell

    var name: String {
        ["Phoenix Feather", "Bloodstone", "Cracked Hourglass", "Iron Skull", "Shattered Crown",
         "Miser's Purse", "Gambler's Die", "Wraith Lantern", "Grave Moss",
         "Crow Feather", "Twin Fang", "Wardstone", "Funeral Bell", "Gilded Edge", "Everburning Coal", "Last Candle", "Iron Spurs",
         "Thorn Crown", "Ashen Banner", "Soul Urn", "Death Knell"][rawValue]
    }

    var desc: String {
        switch self {
        case .phoenix: return "Once per run, rise again with 40% health when you would die."
        case .bloodstone: return "Every foe you slay restores 2 health."
        case .hourglass: return "Your Special recharges 30% faster."
        case .ironSkull: return "+30 max health."
        case .crown: return "Deal +25% damage while above 80% health."
        case .purse: return "Gain 50% more gold from every source."
        case .die: return "Patrons offer you 4 boons to choose from instead of 3."
        case .lantern: return "+1 cast charge, and your casts pierce through a foe."
        case .moss: return "Restore 12% of your max health when entering a chamber."
        case .feather: return "+1 dash charge."
        case .fang: return "The last strike of your combo deals +40% damage."
        case .wardstone: return "The first blow you take in every chamber is turned aside."
        case .bell: return "Deal +20% damage to guardians and champions."
        case .gilded: return "Deal +1% damage for every 10 gold you carry, up to +30%."
        case .coal: return "Your casts burst on impact for 20 damage around them."
        case .candle: return "Below 35% health, deal +25% damage and take 25% less."
        case .spurs: return "Dashing through foes deals 18 damage to each of them."
        case .thorns: return "When you are hurt, every foe close by takes 40 damage."
        case .banner: return "Each chamber cleared without being hit adds +3% damage for the run."
        case .soulUrn: return "Every foe you slay yields 1 more Soul Shard."
        case .knell: return "Every eighth strike that lands is a critical hit."
        }
    }

    var color: UIColor {
        let c: [UInt32] = [0xff7a2a, 0xe0203a, 0x7ad8ff, 0xd8d0c0, 0xffc040, 0xf0c040, 0xc070ff, 0x80ffd0, 0x8adf6a,
                           0x8a90b0, 0xf0f0ff, 0x60c0a0, 0xa0a0c0, 0xffd860, 0xff5a20, 0xffe8a0, 0xb8b0a8,
                           0x6ab060, 0xe0d8c8, 0xb79cff, 0xd0a050]
        return UIColor(hex: c[rawValue])
    }
}

/// Saved whole at every chamber door (see RunStore), so every stored value must be Codable.
final class RunState: Codable {
    static let finalDepth = 2

    let weapon: WeaponKind
    /// Which version of the weapon this run carries.
    var form = 0
    var depth = 0
    var room = 0
    var maxHp: CGFloat
    var hp: CGFloat
    var gold: Int
    var souls = 0
    var revives: Int
    var slots: [Slot: Boon] = [:]
    var passives: [Passive: Rarity] = [:]
    var damageMult: CGFloat
    var attackSpeed: CGFloat = 1
    var rangeMult: CGFloat = 1
    var moveMult: CGFloat
    var maxDash: Int
    var maxCast: Int
    var luck: CGFloat
    var nextReward: Reward
    var kills = 0
    /// Seconds spent fighting and walking, menus not counted.
    var time: Double = 0
    var anvilTaken: Set<String> = []
    var relics: [Relic] = []
    var duos: [Duo] = []
    var phoenixUsed = false
    var damageTakenMult: CGFloat = 1
    var enemyHpMult: CGFloat = 1
    var lastSpecial: Reward?
    // Vows
    var heat = 0
    var enemyDmgMult: CGFloat = 1
    var enemySpeedMult: CGFloat = 1
    var hordeBonus = 0
    var eliteBonus: CGFloat = 0
    var priceMult: CGFloat = 1
    var bossFury = false
    var scarcity = false
    // Descents past the first, the Daily Descent's day (0 for an ordinary run), and chambers cleared unhurt
    var lap = 0
    var banked = false
    var escapeTime: Double = 0
    var daily = 0
    var flawless = 0
    /// Soul Shards from earlier descents of this run, already paid into the Sanctum. Optional, so older saves still load.
    var paid: Int?
    /// What the player sees: everything this run has earned, paid in or not.
    var soulsEarned: Int { (paid ?? 0) + souls }

    init(weapon: WeaponKind, trial: Trial? = nil) {
        let meta = Meta.shared
        self.weapon = weapon
        form = trial?.form ?? meta.held(weapon)
        daily = trial?.day ?? 0
        let vow: (Vow) -> Int = { v in trial.map { $0.vows[v] ?? 0 } ?? meta.vowRank(v) }
        maxHp = 80 + 10 * CGFloat(meta.rank(.vigor))
        hp = maxHp
        damageMult = 1 + 0.05 * CGFloat(meta.rank(.might))
        moveMult = 1 + 0.05 * CGFloat(meta.rank(.haste))
        maxDash = 1 + meta.rank(.fleet)
        maxCast = 2 + meta.rank(.ember)
        luck = 0.02 * CGFloat(meta.rank(.fortune))
        gold = 30 * meta.rank(.greed)
        revives = meta.rank(.rebirth)
        nextReward = .boon(trial?.patron ?? Patron.allCases.randomElement() ?? .pyre)
        heat = trial?.heat ?? meta.heat
        enemyDmgMult = 1 + 0.25 * CGFloat(vow(.pain))
        hordeBonus = 2 * vow(.horde)
        enemyHpMult = 1 + 0.2 * CGFloat(vow(.iron))
        enemySpeedMult = 1 + 0.15 * CGFloat(vow(.haste))
        maxHp = max(30, maxHp - 20 * CGFloat(vow(.frailty)))
        hp = maxHp
        bossFury = vow(.fury) > 0
        scarcity = vow(.scarcity) > 0
        priceMult = scarcity ? 1.4 : 1
        eliteBonus = 0.2 * CGFloat(vow(.chosen))
    }

    var roomType: RoomType {
        if room >= 6 { return .boss }
        if room == 3 { return .shop }
        switch nextReward {
        case .rest: return .rest
        case .altar: return .altar
        default: return .combat
        }
    }

    /// The chamber after the merchant always belongs to the realm's champion.
    var isChampionRoom: Bool { roomType == .combat && room == 4 }

    var isEliteRoom: Bool { roomType == .combat && nextReward == .elite }

    /// Banks the Soul Shards and records the run, whether it ended in play or was given up from the Sanctum.
    func end(won: Bool) {
        RunStore.clear()
        let meta = Meta.shared
        souls = Int((CGFloat(souls) * Meta.heatMult(heat)).rounded())
        meta.data.souls += souls
        if banked {             // already in the Chronicle from its escape; that page is brought up to date
            if !meta.data.history.isEmpty { meta.data.history.removeFirst() }
        } else {
            meta.data.runs += 1
        }
        meta.data.history.insert(RunRecord(weapon: weapon.rawValue, form: form, depth: depth, room: room, won: won || banked, time: time, heat: heat, kills: kills, lap: lap), at: 0)
        meta.data.history = Array(meta.data.history.prefix(30))
        if won && !banked {
            escapeTime = time
            Feats.add("win.w\(weapon.rawValue)")
            Feats.top("heat", heat)
            if time < 900 { Feats.add("fast") }
            Feats.add("wins")
            meta.data.wins += 1
            meta.data.bestHeat = max(meta.data.bestHeat, heat)
            let k = "\(weapon.rawValue)"
            meta.data.bestTimes[k] = min(meta.data.bestTimes[k] ?? .greatestFiniteMagnitude, time)
        }
        meta.data.bestDepth = max(meta.data.bestDepth, depth + 1)
        if daily > 0 {
            var book = meta.data.daily      // a copy, since entering it can also earn feats
            book.enter(self, won: won)
            meta.data.daily = book
        }
        meta.save()
    }

    func hasRelic(_ r: Relic) -> Bool { relics.contains(r) }

    func addRelic(_ r: Relic) {
        guard !relics.contains(r) else { return }
        relics.append(r)
        if daily == 0 || relics.count > 1 { Feats.top("relics", relics.count) }
        switch r {
        case .ironSkull:
            maxHp += 30
            hp += 30
        case .lantern:
            maxCast += 1
        case .feather:
            maxDash += 1
        default:
            break
        }
    }

    func goldGain(_ g: Int) -> Int { hasRelic(.purse) ? Int((CGFloat(g) * 1.5).rounded()) : g }

    func pm(_ p: Passive) -> CGFloat { passives[p]?.mult ?? 0 }
    func has(_ p: Passive) -> Bool { passives[p] != nil }
    func has(_ d: Duo) -> Bool { duos.contains(d) }
    var arms: WeaponForm { weapon.form(form) }

    /// Whether any boon of this patron is carried.
    func follows(_ p: Patron) -> Bool {
        slots.values.contains { $0.patron == p } || passives.keys.contains { $0.patron == p }
    }

    /// Joint boons that could be offered by this patron now: both must already have given something.
    func duosOpen(with p: Patron) -> [Duo] {
        guard follows(p) else { return [] }
        return Duo.allCases.filter { d in
            guard !duos.contains(d), d.pair.contains(p), let other = d.pair.first(where: { $0 != p }) else { return false }
            return follows(other)
        }
    }

    /// Damage from relics that depend on how things stand.
    var relicMult: CGFloat {
        var m: CGFloat = 1
        if hasRelic(.crown) && hp >= maxHp * 0.8 { m *= 1.25 }
        if hasRelic(.gilded) { m *= 1 + min(0.3, CGFloat(gold) / 1000) }
        if hasRelic(.candle) && hp <= maxHp * 0.35 { m *= 1.25 }
        return m
    }
}

// MARK: - Hellforge anvil upgrades

struct AnvilOption {
    let id: String
    let title: String
    let desc: String
    let once: Bool
    let apply: (RunState) -> Void

    static let all: [AnvilOption] = [
        AnvilOption(id: "edge", title: "Honed Edge", desc: "+15% damage with everything.", once: false) { $0.damageMult *= 1.15 },
        AnvilOption(id: "grip", title: "Quickened Grip", desc: "+12% attack speed.", once: false) { $0.attackSpeed += 0.12 },
        AnvilOption(id: "reach", title: "Long Reach", desc: "+15% attack range.", once: false) { $0.rangeMult += 0.15 },
        AnvilOption(id: "heart", title: "Forged Heart", desc: "+20 max health.", once: false) { r in
            r.maxHp += 20
            r.hp += 20
        },
        AnvilOption(id: "greaves", title: "Swift Greaves", desc: "+10% move speed.", once: false) { $0.moveMult += 0.1 },
        AnvilOption(id: "flask", title: "Ember Flask", desc: "+1 cast charge.", once: true) { $0.maxCast += 1 },
        AnvilOption(id: "wing", title: "Wingstep", desc: "+1 dash charge.", once: true) { $0.maxDash += 1 },
        AnvilOption(id: "mend", title: "Searing Mend", desc: "Fully restore your health.", once: false) { $0.hp = $0.maxHp },
    ]
}

// MARK: - Cursed altar bargains

struct Bargain {
    let title: String
    let cost: String
    let gain: String
    let available: (RunState) -> Bool
    let apply: (RunState) -> Void

    static let all: [Bargain] = [
        Bargain(title: "Blood Price", cost: "Lose 25% of your max health.", gain: "Gain a Legendary boon.",
                available: { $0.maxHp > 60 }, apply: { r in
                    r.maxHp = (r.maxHp * 0.75).rounded()
                    r.hp = min(r.hp, r.maxHp)
                }),
        Bargain(title: "Gilded Chains", cost: "Take 20% more damage for the rest of the run.", gain: "Gain 200 gold.",
                available: { _ in true }, apply: { r in
                    r.damageTakenMult *= 1.2
                    r.gold += r.goldGain(200)
                }),
        Bargain(title: "Soul Tithe", cost: "Pay 60 gold.", gain: "Gain 45 Soul Shards.",
                available: { $0.gold >= 60 }, apply: { r in
                    r.gold -= 60
                    r.souls += 45
                }),
        Bargain(title: "Hunger of the Pit", cost: "Lose 15 max health.", gain: "+20% damage with everything.",
                available: { $0.maxHp > 40 }, apply: { r in
                    r.maxHp -= 15
                    r.hp = min(r.hp, r.maxHp)
                    r.damageMult *= 1.2
                }),
        Bargain(title: "Pact of Ruin", cost: "Foes have 25% more health for the rest of the run.", gain: "Gain a random Relic.",
                available: { r in Relic.allCases.contains { !r.relics.contains($0) && $0.isOpen } }, apply: { r in
                    r.enemyHpMult *= 1.25
                    if let rel = Relic.allCases.filter({ !r.relics.contains($0) && $0.isOpen }).randomElement(using: &Fate.dice) { r.addRelic(rel) }
                }),
    ]
}

struct ChoiceCard {
    let tag: String
    let title: String
    let sub: String
    let desc: String
    let color: UIColor
    let accent: UIColor
    let icon: Reward?
    let action: () -> Void
}
