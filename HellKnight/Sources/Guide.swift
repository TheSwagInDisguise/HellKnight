import SpriteKit
import UIKit

/// The first lesson: one thing at a time in an empty hall, before anything attacks.
final class Guide: SKNode {
    enum Step: Int { case move, attack, dash, special, cast }

    private let steps: [(Step, String, String)] = [
        (.move, "Move", "Drag anywhere on this side of the screen"),
        (.attack, "Attack", "Tap for a strike, or hold to keep the combo going"),
        (.dash, "Dash", "Nothing can hurt you while you dash. It also cuts an attack short"),
        (.special, "Special", "Your weapon's great blow. It needs a moment to recover"),
        (.cast, "Cast", "Throw fire from afar. The number shows how many are left"),
    ]
    private var i = 0
    private var walked: CGFloat = 0
    private let area: CGSize
    private weak var controls: Controls?
    private let ring = SKSpriteNode(texture: Tex.ringTex(), size: CGSize(width: 150, height: 150))
    private let title = makeLabel("", size: 22, color: Ink.gold, font: Font.title)
    private let text = makeLabel("", size: 15, color: Ink.bone, font: Font.medium)
    private let done: () -> Void

    init(size: CGSize, controls: Controls, done: @escaping () -> Void) {
        area = size
        self.controls = controls
        self.done = done
        super.init()
        zPosition = 400
        let back = SKSpriteNode(texture: Tex.panel(400, 74, fillAlpha: 0.85), size: CGSize(width: 408, height: 82))
        let y = size.height * 0.2
        back.position = CGPoint(x: 0, y: y)
        addChild(back)
        title.position = CGPoint(x: 0, y: y + 16)
        text.position = CGPoint(x: 0, y: y - 12)
        for l in [title, text] {
            l.zPosition = 1
            addChild(l)
        }
        text.numberOfLines = 2
        text.preferredMaxLayoutWidth = 370
        ring.color = Ink.gold
        ring.colorBlendFactor = 1
        ring.run(.repeatForever(.sequence([.scale(to: 1.15, duration: 0.5), .scale(to: 1, duration: 0.5)])))
        addChild(ring)
        let skip = Button("Skip guide", size: CGSize(width: 120, height: 32), fontSize: 11) { [weak self] in self?.finish() }
        skip.priority = 5
        skip.zPosition = 2
        skip.position = CGPoint(x: 0, y: y - 62)
        addChild(skip)
        show()
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    private func show() {
        let s = steps[i]
        setKerned(title, s.1.uppercased(), kern: 3)
        text.text = s.2
        guard let c = controls else { return }
        let act: Act?
        switch s.0 {
        case .move: act = nil
        case .attack: act = .attack
        case .dash: act = .dash
        case .special: act = .special
        case .cast: act = .cast
        }
        ring.position = act.flatMap { c.pads[$0]?.position } ?? c.joyRest
        let d = act.map { (c.padRadius[$0] ?? 40) * Settings.padScale * 2.7 } ?? 170
        ring.size = CGSize(width: d, height: d)
    }

    func did(_ s: Step, amount: CGFloat = 1) {
        guard i < steps.count, steps[i].0 == s else { return }
        if s == .move {
            walked += amount
            if walked < 170 { return }
        }
        sfx(.pickup, 0.6)
        i += 1
        if i < steps.count { show() } else { finish() }
    }

    func finish() {
        guard parent != nil else { return }
        i = steps.count
        removeFromParent()
        Settings.guideDone = true
        done()
    }
}
