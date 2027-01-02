import SpriteKit
import UIKit

/// The player's own preferences, kept apart from game progress.
enum Settings {
    private static let d = UserDefaults.standard

    private static func number(_ key: String, _ fallback: Double) -> Double { d.object(forKey: key) == nil ? fallback : d.double(forKey: key) }

    static var music: Float {
        get { Float(number("set.music", 0.7)) }
        set { d.set(Double(newValue), forKey: "set.music"); Audio.shared.applyVolumes() }
    }
    static var effects: Float {
        get { Float(number("set.effects", 0.9)) }
        set { d.set(Double(newValue), forKey: "set.effects"); Audio.shared.applyVolumes() }
    }
    static var haptics: Bool {
        get { number("set.haptics", 1) > 0 }
        set { d.set(newValue ? 1.0 : 0.0, forKey: "set.haptics") }
    }
    /// 0 off, 0.5 low, 1 full.
    static var shake: CGFloat {
        get { CGFloat(number("set.shake", 1)) }
        set { d.set(Double(newValue), forKey: "set.shake") }
    }
    /// For anyone bothered by flashing: dim light bursts, no white hits, a faint red when hurt.
    static var calmFlashes: Bool {
        get { calm ?? { let v = number("set.calm", 0) > 0; calm = v; return v }() }
        set { calm = newValue; d.set(newValue ? 1.0 : 0.0, forKey: "set.calm") }
    }
    private static var calm: Bool?
    static var padScale: CGFloat {
        get { CGFloat(number("set.padScale", 1)) }
        set { d.set(Double(newValue), forKey: "set.padScale") }
    }
    static var leftHanded: Bool {
        get { number("set.lefty", 0) > 0 }
        set { d.set(newValue ? 1.0 : 0.0, forKey: "set.lefty") }
    }
    /// How far the player has dragged a button from its usual place.
    static func nudge(_ a: Act) -> CGPoint {
        CGPoint(x: number("set.pad\(a.rawValue).x", 0), y: number("set.pad\(a.rawValue).y", 0))
    }
    static func setNudge(_ a: Act, _ p: CGPoint?) {
        d.set(p.map { Double($0.x) }, forKey: "set.pad\(a.rawValue).x")
        d.set(p.map { Double($0.y) }, forKey: "set.pad\(a.rawValue).y")
    }
    /// People who have already played don't need the lesson.
    static var guideDone: Bool {
        get { d.object(forKey: "set.guideDone") == nil ? Meta.shared.data.runs > 0 : d.bool(forKey: "set.guideDone") }
        set { d.set(newValue, forKey: "set.guideDone") }
    }
}

/// The run in progress, written at the door of every chamber.
enum RunStore {
    private static let key = "hellknight.run.v1"

    static var exists: Bool { UserDefaults.standard.data(forKey: key) != nil }

    static func save(_ r: RunState) {
        if let d = try? JSONEncoder().encode(r) { UserDefaults.standard.set(d, forKey: key) }
    }

    static func clear() { UserDefaults.standard.removeObject(forKey: key) }

    /// Lays the saved values over a fresh run, so a run saved by an older version still opens after new fields are added.
    static func load() -> RunState? {
        guard let d = UserDefaults.standard.data(forKey: key),
              let saved = (try? JSONSerialization.jsonObject(with: d)) as? [String: Any],
              let blank = try? JSONEncoder().encode(RunState(weapon: .blade)),
              var all = (try? JSONSerialization.jsonObject(with: blank)) as? [String: Any] else { return nil }
        all.merge(saved) { _, s in s }
        guard let merged = try? JSONSerialization.data(withJSONObject: all) else { return nil }
        return try? JSONDecoder().decode(RunState.self, from: merged)
    }

    /// "Ossuary Wastes · Chamber 3"
    static func place(_ r: RunState) -> String {
        let where_: String
        switch r.roomType {
        case .boss: where_ = "Guardian"
        case .shop: where_ = "Merchant"
        default: where_ = "Chamber \(r.room + 1)"
        }
        return "\(Palette.of(r.depth).name) · \(where_)"
    }
}

// MARK: - Settings screen

/// Used from the title and from the pause screen.
final class SettingsPanel: SKNode {
    private let area: CGSize
    private let inGame: Bool
    private let onChange: () -> Void
    private let onClose: () -> Void
    private let onEdit: () -> Void

    init(size: CGSize, inGame: Bool, onChange: @escaping () -> Void, onEdit: @escaping () -> Void, onClose: @escaping () -> Void) {
        area = size
        self.inGame = inGame
        self.onChange = onChange
        self.onEdit = onEdit
        self.onClose = onClose
        super.init()
        build()
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    private func build() {
        removeAllChildren()
        let W = area.width, H = area.height
        let pw = min(700, W - 120), ph = min(352, H - 40)
        let panel = SKSpriteNode(texture: Tex.panel(pw, ph, fillAlpha: 0.92), size: CGSize(width: pw + 8, height: ph + 8))
        addChild(panel)
        let head = makeLabel("SETTINGS", size: 20, color: Ink.bone, font: Font.title, kern: 5)
        head.position = CGPoint(x: 0, y: ph / 2 - 26)
        head.zPosition = 1
        addChild(head)

        let colW = (pw - 60) / 2
        let rowH = min(44, (ph - 110) / 6)
        func at(_ col: Int, _ row: Int) -> CGPoint {
            CGPoint(x: CGFloat(col == 0 ? -1 : 1) * (colW / 2 + 10), y: ph / 2 - 62 - rowH * (CGFloat(row) + 0.2))
        }
        func name(_ text: String, _ p: CGPoint) {
            let l = makeLabel(text, size: 13, color: Ink.bone, font: Font.bold, align: .left)
            l.position = CGPoint(x: p.x - colW / 2, y: p.y)
            l.zPosition = 1
            addChild(l)
        }
        func button(_ text: String, _ width: CGFloat, _ p: CGPoint, _ act: @escaping () -> Void) {
            let b = Button(text, size: CGSize(width: width, height: rowH - 8), fontSize: 12) { [weak self] in
                act()
                self?.build()
                self?.onChange()
            }
            b.priority = 30
            b.zPosition = 2
            b.position = p
            addChild(b)
        }
        func toggle(_ text: String, _ value: String, _ col: Int, _ row: Int, _ act: @escaping () -> Void) {
            let p = at(col, row)
            name(text, p)
            button(value, 104, CGPoint(x: p.x + colW / 2 - 52, y: p.y), act)
        }
        func slider(_ text: String, _ value: Float, _ row: Int, _ set: @escaping (Float) -> Void) {
            let p = at(0, row)
            name(text, p)
            let right = p.x + colW / 2
            let n = Int((value * 10).rounded())
            for i in 0..<10 {
                let s = SKSpriteNode(color: i < n ? Ink.blood.scaled(1.3) : UIColor(white: 1, alpha: 0.12), size: CGSize(width: 6, height: 14))
                s.position = CGPoint(x: right - 110 + CGFloat(i) * 8, y: p.y)
                s.zPosition = 1
                addChild(s)
            }
            button("−", 30, CGPoint(x: right - 134, y: p.y)) { set(Float(max(0, n - 1)) / 10) }
            button("+", 30, CGPoint(x: right - 15, y: p.y)) { set(Float(min(10, n + 1)) / 10) }
        }
        slider("Music", Settings.music, 0) { Settings.music = $0 }
        slider("Effects", Settings.effects, 1) { Settings.effects = $0 }
        toggle("Vibration", Settings.haptics ? "On" : "Off", 0, 2) { Settings.haptics.toggle(); Haptics.light() }
        toggle("Screen shake", Settings.shake == 0 ? "Off" : (Settings.shake < 1 ? "Low" : "Full"), 0, 3) {
            Settings.shake = Settings.shake == 0 ? 0.5 : (Settings.shake < 1 ? 1 : 0)
        }
        toggle("Guide", Settings.guideDone ? "Show again" : "Next run", 0, 4) { Settings.guideDone.toggle() }
        toggle("Flashes", Settings.calmFlashes ? "Reduced" : "Full", 0, 5) { Settings.calmFlashes.toggle() }
        toggle("Button size", Settings.padScale < 1 ? "Small" : (Settings.padScale > 1 ? "Large" : "Medium"), 1, 0) {
            Settings.padScale = Settings.padScale < 1 ? 1 : (Settings.padScale > 1 ? 0.85 : 1.18)
        }
        toggle("Left-handed", Settings.leftHanded ? "On" : "Off", 1, 1) { Settings.leftHanded.toggle() }
        let e = at(1, 2)
        name("Button places", e)
        button("Move them", 104, CGPoint(x: e.x + colW / 2 - 52, y: e.y)) { [weak self] in self?.onEdit() }
        if !inGame {
            toggle("Graphics", RenderMode.is3D ? "3D" : "2D", 1, 3) { [weak self] in
                RenderMode.is3D.toggle()
                (self?.scene?.view?.window?.rootViewController as? GameViewController)?.apply3D()
            }
        }
        toggle("Speed readout", RenderMode.showsStats ? "On" : "Off", 1, inGame ? 3 : 4) { RenderMode.showsStats.toggle() }

        let done = Button("Done", size: CGSize(width: 180, height: 38), accent: Ink.blood, fontSize: 15) { [weak self] in self?.onClose() }
        done.priority = 30
        done.zPosition = 2
        done.position = CGPoint(x: 0, y: -ph / 2 + 30)
        addChild(done)
    }
}

// MARK: - Moving the buttons

/// Lets the player drag the four action buttons anywhere on their half of the screen.
final class PadEditor: SKNode {
    private let area: CGSize
    private let safe: UIEdgeInsets
    let pads = Controls()
    private var drag: (touch: UITouch, act: Act, from: CGPoint, nudge: CGPoint)?

    init(size: CGSize, safe: UIEdgeInsets, onClose: @escaping () -> Void) {
        area = size
        self.safe = safe
        super.init()
        zPosition = 700
        addChild(SKSpriteNode(color: UIColor(white: 0.02, alpha: 0.97), size: CGSize(width: size.width + 80, height: size.height + 80)))
        let l = makeLabel("Drag a button to where your thumb wants it", size: 16, color: Ink.bone, font: Font.medium)
        l.position = CGPoint(x: 0, y: size.height / 2 - 60)
        l.zPosition = 1
        addChild(l)
        pads.zPosition = 1
        addChild(pads)
        pads.layout(size, safe)
        let reset: () -> Void = { [weak self] in
            for a in [Act.attack, .special, .cast, .dash] { Settings.setNudge(a, nil) }
            guard let s = self else { return }
            s.pads.layout(s.area, s.safe)
        }
        let row: [(String, () -> Void)] = [("Reset", reset), ("Done", onClose)]
        for (i, item) in row.enumerated() {
            let b = Button(item.0, size: CGSize(width: 130, height: 38), accent: i == 1 ? Ink.blood : nil, fontSize: 14, onTap: item.1)
            b.priority = 60
            b.zPosition = 3
            b.position = CGPoint(x: i == 0 ? -75 : 75, y: size.height / 2 - 100)
            addChild(b)
        }
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    func began(_ t: UITouch) {
        let p = t.location(in: self)
        if drag == nil, let a = pads.padAt(p) { drag = (t, a, p, Settings.nudge(a)) }
    }

    func moved(_ t: UITouch) {
        guard let d = drag, d.touch == t else { return }
        var delta = t.location(in: self) - d.from
        if Settings.leftHanded { delta.x = -delta.x }
        let before = Settings.nudge(d.act)
        Settings.setNudge(d.act, d.nudge + delta)
        pads.layout(area, safe)
        // Keep it on the screen and off the joystick's half.
        if let at = pads.pads[d.act]?.position {
            let r = (pads.padRadius[d.act] ?? 40) * Settings.padScale
            let x = Settings.leftHanded ? -at.x : at.x
            if x < area.width * 0.1 + r || x > area.width / 2 - r || abs(at.y) > area.height / 2 - r {
                Settings.setNudge(d.act, before)
                pads.layout(area, safe)
            }
        }
    }

    func ended(_ t: UITouch) { if drag?.touch == t { drag = nil } }
}
