import SpriteKit
import UIKit

/// Everyone who has something to say to the knight.
enum Voice: String {
    case ignar, sereth, kharos, vey, ombrae, keeper, gorrath, vexis, malphor

    static func of(_ p: Patron) -> Voice { ([.ignar, .sereth, .kharos, .vey, .ombrae] as [Voice])[p.rawValue] }
    static func guardian(_ depth: Int) -> Voice { ([.gorrath, .vexis, .malphor] as [Voice])[min(max(depth, 0), 2)] }

    var name: String {
        switch self {
        case .ignar: return Patron.pyre.name
        case .sereth: return Patron.rime.name
        case .kharos: return Patron.tempest.name
        case .vey: return Patron.sanguine.name
        case .ombrae: return Patron.umbral.name
        case .keeper: return "Oswin, Keeper of Ash"
        case .gorrath: return Boss.names[0]
        case .vexis: return Boss.names[1]
        case .malphor: return Boss.names[2]
        }
    }

    var color: UIColor {
        switch self {
        case .ignar: return Patron.pyre.color
        case .sereth: return Patron.rime.color
        case .kharos: return Patron.tempest.color
        case .vey: return Patron.sanguine.color
        case .ombrae: return Patron.umbral.color
        case .keeper: return UIColor(hex: 0xffb860)
        case .gorrath: return UIColor(hex: 0xff6a1f)
        case .vexis: return UIColor(hex: 0x9dff6e)
        case .malphor: return UIColor(hex: 0x9a7cff)
        }
    }

    var face: SKTexture { SKTexture(imageNamed: "face_\(rawValue)") }
}

/// How things stand when somebody speaks.
struct Moment {
    var met = 0
    var runs = Meta.shared.data.runs
    var wins = Meta.shared.data.wins
    var last = Meta.shared.data.history.first
    var run: RunState?

    var hurt: Bool { run.map { $0.hp < $0.maxHp * 0.35 } ?? false }
    func follows(_ p: Patron) -> Bool { run?.follows(p) ?? false }
    var fellAt: Int? { last.flatMap { $0.won ? nil : $0.depth } }
    var fellToGuardian: Bool { last.map { !$0.won && $0.room >= 6 } ?? false }
}

/// One thing somebody may say. Each is said once; the first that fits is chosen, so the order is the order of importance.
struct Line {
    let id: String
    let pages: [String]
    let fits: (Moment) -> Bool

    init(_ id: String, _ pages: String..., when fits: @escaping (Moment) -> Bool = { _ in true }) {
        self.id = id
        self.pages = pages
        self.fits = fits
    }
}

enum Story {
    /// The next thing this voice has to say, marked as said. Nil once they have said everything that fits.
    static func next(_ v: Voice, run: RunState? = nil) -> [String]? {
        let meta = Meta.shared
        var m = Moment()
        m.met = meta.data.met[v.rawValue] ?? 0
        m.run = run
        meta.data.met[v.rawValue] = m.met + 1
        defer { meta.save() }
        for l in lines(v) {
            let key = "\(v.rawValue).\(l.id)"
            if meta.data.said.contains(key) || !l.fits(m) { continue }
            meta.data.said.append(key)
            return l.pages
        }
        return nil
    }

    /// A patron always greets you: something new if there is anything, otherwise an old refrain.
    static func greeting(_ p: Patron, run: RunState) -> String {
        next(.of(p), run: run)?.first ?? refrains(p).randomElement() ?? ""
    }

    private static func refrains(_ p: Patron) -> [String] {
        switch p {
        case .pyre: return ["Burn brightly, or burn out. Both please me.", "Take the flame. Do not hold it carefully.", "Ah, my favourite kindling."]
        case .rime: return ["Be still, and choose.", "The cold is patient. So am I.", "Take this. It will not keep you warm."]
        case .tempest: return ["Quickly! The sky does not wait!", "Strike first, knight. Strike loudest.", "Can you hear it rolling in?"]
        case .sanguine: return ["Drink, child, and be mended.", "What you spill, I gather.", "Another wound. Another blessing."]
        case .umbral: return ["You were not seen. I made certain.", "Choose. I already know which.", "Quiet, now. Something is listening."]
        }
    }

    private static func lines(_ v: Voice) -> [Line] {
        switch v {
        case .ignar: return [
            Line("hello", "A knight, still walking after the grave? Good. I am Ignar. Let us set something alight."),
            Line("won", "You broke the king's throne and still the pit spat you back. I would burn the oath itself, if I could find it.") { $0.wins > 0 },
            Line("gorrath", "Gorrath cut you down? He was my smith once. He stole the furnace. Go and take it back.") { $0.fellAt == 0 && $0.fellToGuardian },
            Line("hurt", "Look at you, all but ash. That is when a fire is hottest.") { $0.hurt },
            Line("rime", "I smell frost on you. Sereth. She was my wife, before she was a widow.") { $0.follows(.rime) },
            Line("again", "You die well, knight. You also die often. Take more fire.") { $0.runs >= 3 },
            Line("king", "Your king begged my flame, once, to hold back the dark. I gave it. He did not give it back.") { $0.met >= 3 },
            Line("umbral", "Do not let Ombrae whisper to you about me. I know precisely what I did.") { $0.follows(.umbral) },
            Line("runs", "Ten descents! The dead make wagers on you now. I have mine on fire.") { $0.runs >= 10 },
            Line("truth", "It was I who lit the crown on his head. He asked for a light that would never die. I should have asked why.") { $0.met >= 6 && $0.wins > 0 },
        ]
        case .sereth: return [
            Line("hello", "You walk in a place that burns, and yet you shiver. I am Sereth. Come closer to the cold."),
            Line("won", "So he fell. I felt every flame in the deep lean, for one breath. Then they stood again.") { $0.wins > 0 },
            Line("pyre", "Ignar's soot is on your hands. Did he call me his widow? He is not dead. I only wish it.") { $0.follows(.pyre) },
            Line("hurt", "You are bleeding. Let it freeze. It hurts less, and then not at all.") { $0.hurt },
            Line("vexis", "The Matron of Bones took you. She buries her children again each night. Be kind, and be quick.") { $0.fellAt == 1 && $0.fellToGuardian },
            Line("again", "Back so soon. The snow had not yet covered your steps.") { $0.runs >= 3 },
            Line("oath", "Your oath is why you wake. You swore to guard him past death. How literal the old words are.") { $0.met >= 3 },
            Line("sanguine", "Vey calls it mercy. I have seen what is left of the ones she saves.") { $0.follows(.sanguine) },
            Line("runs", "Do you count them, your deaths? I do. I have pressed each one, like a flower in ice.") { $0.runs >= 10 },
            Line("truth", "I offered your king a quiet winter's end. He chose to be a fire that eats its own house. I grieve for him still.") { $0.met >= 6 && $0.wins > 0 },
        ]
        case .kharos: return [
            Line("hello", "HA! A living spark in all this gloom! Kharos, Herald of Storms! Hold out your sword!"),
            Line("won", "The Abyssal King, thrown down! I heard it from the clouds! Now do it FASTER!") { $0.wins > 0 },
            Line("hurt", "Barely standing? Perfect! Lightning loves a lonely tree!") { $0.hurt },
            Line("rime", "Chill and thunder together? That is HAIL, my friend, and hail breaks roofs!") { $0.follows(.rime) },
            Line("malphor", "You reached the king's own hall and fell there! Next time, knight, knock HARDER!") { $0.fellAt == 2 },
            Line("again", "Again! Again! That is the only word a storm knows!") { $0.runs >= 3 },
            Line("sky", "I have not seen the sky since the pit closed. Climb for me. Tell me if it still rains.") { $0.met >= 3 },
            Line("umbral", "Ombrae walks in the dark between flashes. We are not friends. We are only never apart.") { $0.follows(.umbral) },
            Line("runs", "Ten times into the deep! They will name a season after you!") { $0.runs >= 10 },
            Line("truth", "I carried the king's war-cry to every tower. Not one answered. I never told him. Tell him for me.") { $0.met >= 6 && $0.wins > 0 },
        ]
        case .vey: return [
            Line("hello", "Oh, my poor broken child. I am Mother Vey. Give me your wounds, and I shall give you theirs."),
            Line("won", "You killed him, and you wept. I tasted it. Do not be ashamed, little saint.") { $0.wins > 0 },
            Line("hurt", "Hush. So much of you is already mine. Take this before the rest follows.") { $0.hurt },
            Line("umbral", "There is a shadow in your blood, dear one. Ombrae's. It does so make it sweet.") { $0.follows(.umbral) },
            Line("ossuary", "You fell among the bones. I sat with you until you woke. You talk in your sleep.") { $0.fellAt == 1 },
            Line("again", "Every time you die, I keep a drop. You would be surprised how much I have.") { $0.runs >= 3 },
            Line("eyes", "I closed my eyes when the pit opened. I have been told it is worse than I imagine.") { $0.met >= 3 },
            Line("pyre", "Ignar cauterises. I heal. Remember which of us you called for first.") { $0.follows(.pyre) },
            Line("runs", "Ten deaths, and still you rise for the bell. There were martyrs with less.") { $0.runs >= 10 },
            Line("truth", "He asked me to keep you all alive. His whole guard. Only you were strong enough to bear it. Forgive me.") { $0.met >= 6 && $0.wins > 0 },
        ]
        case .ombrae: return [
            Line("hello", "Do not look for my face. It is Ombrae who speaks. I have watched you die. You do it honestly."),
            Line("won", "You think you won. The throne was empty for one heartbeat. I looked at what sat down.") { $0.wins > 0 },
            Line("hurt", "Your light is nearly out. Good. It is so much easier to hide you.") { $0.hurt },
            Line("tempest", "Kharos is loud on you. No matter. Everyone looks at the flash. No one looks behind it.") { $0.follows(.tempest) },
            Line("king", "The king saw you before he struck. He knew your name. Did you hear him say it?") { $0.fellAt == 2 && $0.fellToGuardian },
            Line("again", "The Keeper lies to you. Kindly. Ask him whose ash it is.") { $0.runs >= 3 },
            Line("one", "Others came before you, in that same armour. I am fond of this one.") { $0.met >= 3 },
            Line("sanguine", "Mother Vey counts your heartbeats. I count hers. She has not had one in some time.") { $0.follows(.sanguine) },
            Line("runs", "Ten times. The door is learning your shape.") { $0.runs >= 10 },
            Line("truth", "An oath ends when the one who holds it lets go. Not you. Him. Make him let go.") { $0.met >= 6 && $0.wins > 0 },
        ]
        case .keeper: return [
            Line("hello", "Awake, are you? Easy. The first time is the worst. I am Oswin. I keep the fires here, and sweep up after.",
                 "You swore to guard the king beyond death. Well. This is beyond. He sits at the bottom of all this, and he is not what he was.",
                 "Go down. Put an end to it. And when it puts an end to you, I will have the lamp lit."),
            Line("win1", "You did it. I heard the great bell crack from here. And yet here you stand, dripping on my floor.",
                 "The throne does not stay empty, knight. Whatever wears him simply gets up again. But I saw your hands shake less, this time.") { $0.wins == 1 },
            Line("win2", "Twice, now. I kept some of his ash, the first time. This morning it was gone. I expect he needed it.") { $0.wins == 2 },
            Line("win3", "Let me tell you whose ash I sweep. It is yours. Every knight of his guard, and every time you have fallen. I keep you all together.",
                 "Three times you have beaten him. He is slower to rise. I think he is beginning to want to stay down.") { $0.wins == 3 },
            Line("win5", "I had a dream that the king came up those stairs, an old man, tired, and asked if there was soup.",
                 "Five times. Once more, knight. And once more after that. Oaths wear thin the way steps do.") { $0.wins >= 5 },
            Line("death1", "There you are. I kept your place by the fire. Tell me what killed you, and we shall see it does not manage it twice.",
                 "Bring me the shards of the souls you free. The altar there will hammer them into you. It only hurts for a moment.") { $0.runs == 1 && $0.wins == 0 },
            Line("gorrath", "Gorrath, was it? He forged your armour, you know. He knows every seam. Do not stand in front of him when he lowers his head.") { $0.fellToGuardian && $0.fellAt == 0 },
            Line("vexis", "Ah. The Matron. She taught the king to read. Keep moving, and do not listen when she calls you by a child's name.") { $0.fellToGuardian && $0.fellAt == 1 },
            Line("malphor", "You stood before him, then. Did he know you? No, do not tell me. Sit. Eat something.") { $0.fellToGuardian && $0.fellAt == 2 },
            Line("forms", "Those arms on the rack are not the only ones. The others who wore that armour left theirs. A few shards will wake them.") { $0.runs >= 2 },
            Line("champions", "Past the merchant, in each realm, something always waits. Ashmaw. Poor Ser Morrow. The Eyes. They were set there to stop you. You particularly.") { $0.runs >= 3 },
            Line("vows", "If it grows easy, there are the Vows. Bind yourself to harder terms, and the souls come thicker. I do not recommend it. You will do it anyway.") { $0.wins >= 1 && $0.runs >= 4 },
            Line("patrons", "The patrons quarrel, but carry gifts from two of them and they will sometimes agree on a third. It is the nearest thing to peace we have down here.") { $0.runs >= 5 },
            Line("morrow", "Ser Morrow held the gate the night it all came down. No one told him he could stop. Be quick with him.") { $0.runs >= 7 },
            Line("ten", "I have swept these stairs ten times for you. I do not mind. It was very quiet, before.") { $0.runs >= 10 },
            Line("long", "You could stay, you know. Up here, by the fire. He would wait. He is very good at waiting. No? No. I thought not.") { $0.runs >= 15 },
        ]
        case .gorrath: return [
            Line("hello", "I know that armour. I beat every plate of it myself. Come here, and I will take it back in pieces."),
            Line("won", "They say the king fell. They say it was you. Then I have failed twice, and I will not a third time.") { $0.wins > 0 },
            Line("again", "The same dents. The same knight. I should have made you softer.") { $0.runs >= 2 },
            Line("many", "Do you know what it is to tend a fire that hates you? Strike, then. Let it out.") { $0.met >= 4 },
        ]
        case .vexis: return [
            Line("hello", "Hush, now. You will wake the little ones. They have only just stopped crying."),
            Line("won", "You hurt my boy. My king. He came to me in the night with no crown on, and he wept. I shall not forgive it.") { $0.wins > 0 },
            Line("again", "You keep getting out of bed, child. I shall tuck you deeper.") { $0.met >= 1 },
            Line("many", "I had names for all of them once. Lend me yours. I will take such care of it.") { $0.met >= 4 },
        ]
        case .malphor: return [
            Line("hello", "One of mine. The last of my guard, come home at the end of the world. Kneel, and be done with it."),
            Line("won", "Again you come up those steps. You have killed me before. I remember it as one remembers a kindness.") { $0.wins > 0 },
            Line("again", "You are late to your post, knight. I have been so long without a watch.") { $0.met >= 1 },
            Line("three", "I asked them for a light that would not die. Look at it. Look at what I asked for. Do not stop this time.") { $0.wins >= 3 },
            Line("release", "I hold your oath here, in this hand. I have tried to open it. Help me open it.") { $0.wins >= 5 },
        ]
        }
    }
}

// MARK: - Somebody speaking

/// A portrait and a speech box across the foot of the screen. A touch turns the page.
final class TalkPanel: SKNode {
    private let pages: [String]
    private let voice: Voice
    private let area: CGSize
    private let done: () -> Void
    private var page = 0
    private let words: SKLabelNode
    private let more: SKLabelNode

    init(size: CGSize, voice: Voice, pages: [String], done: @escaping () -> Void) {
        self.pages = pages
        self.voice = voice
        self.done = done
        area = size
        words = makeLabel("", size: 16, color: Ink.bone, font: Font.medium, align: .left)
        more = makeLabel("", size: 10, color: Ink.boneDark, font: Font.bold, align: .right)
        super.init()
        zPosition = 480
        let W = size.width, H = size.height
        let dim = SKSpriteNode(color: UIColor(white: 0, alpha: 0.55), size: CGSize(width: W + 60, height: H + 60))
        addChild(dim)
        let ph: CGFloat = 132, pw = min(820, W - 110)
        let box = SKSpriteNode(texture: Tex.panel(pw, ph, fillAlpha: 0.94), size: CGSize(width: pw + 8, height: ph + 8))
        box.position = CGPoint(x: 0, y: -H / 2 + ph / 2 + 18)
        box.zPosition = 1
        addChild(box)
        let tall = min(H * 0.78, 340)
        let face = SKSpriteNode(texture: voice.face, size: CGSize(width: tall * 0.8, height: tall))
        face.anchorPoint = CGPoint(x: 0.5, y: 0)
        face.position = CGPoint(x: -pw / 2 + tall * 0.36, y: -H / 2 + 20)
        face.zPosition = 2
        let glow = SKSpriteNode(texture: Tex.glow(), size: CGSize(width: tall * 1.5, height: tall * 1.5))
        glow.color = voice.color
        glow.colorBlendFactor = 1
        glow.blendMode = .add
        glow.alpha = 0.3
        glow.position = CGPoint(x: face.position.x, y: face.position.y + tall * 0.55)
        glow.zPosition = 0.5
        addChild(glow)
        addChild(face)
        face.alpha = 0
        face.position.x -= 24
        face.run(.group([.fadeIn(withDuration: 0.3), .moveBy(x: 24, y: 0, duration: 0.3)]))
        let left = -pw / 2 + tall * 0.76 + 8
        let who = makeLabel(voice.name, size: 15, color: voice.color, font: Font.title, align: .left)
        who.position = CGPoint(x: left, y: box.position.y + ph / 2 - 24)
        who.zPosition = 3
        addChild(who)
        words.numberOfLines = 0
        words.lineBreakMode = .byWordWrapping
        words.preferredMaxLayoutWidth = pw / 2 - left - 22
        words.verticalAlignmentMode = .top
        words.position = CGPoint(x: left, y: box.position.y + ph / 2 - 40)
        words.zPosition = 3
        addChild(words)
        more.position = CGPoint(x: pw / 2 - 16, y: box.position.y - ph / 2 + 14)
        more.zPosition = 3
        addChild(more)
        let whole = Button("", size: CGSize(width: W, height: H), texture: Tex.glow()) { [weak self] in self?.turn() }
        whole.bg.alpha = 0.01
        whole.priority = 40
        whole.zPosition = 4
        addChild(whole)
        show()
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    private func show() {
        words.text = pages[page]
        words.alpha = 0
        words.run(.fadeIn(withDuration: 0.25))
        more.text = page + 1 < pages.count ? "TOUCH TO GO ON" : "TOUCH TO CLOSE"
    }

    private func turn() {
        sfx(.ui, 0.6)
        page += 1
        if page < pages.count { show() } else { done() }
    }
}

extension GameScene {
    /// Holds the fight while a guardian speaks, then goes on with it.
    func talk(_ v: Voice, _ pages: [String], then go: @escaping () -> Void) {
        guard state == .playing, overlay == nil else { go(); return }
        state = .choosing
        controls.reset()
        let t = TalkPanel(size: size, voice: v, pages: pages) { [weak self] in
            self?.closeOverlay()
            go()
        }
        hud.addChild(t)
        overlay = t
        hud.pauseButton.isHidden = true
    }
}
