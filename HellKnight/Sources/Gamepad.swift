import GameController
import SpriteKit

/// Reads a connected game controller once per frame.
final class Gamepad {
    static let shared = Gamepad()

    private(set) var stick = CGPoint.zero
    private(set) var pressed = Set<Key>()
    private(set) var down = Set<Key>()

    enum Key { case a, b, x, y, menu, up, down, left, right }

    var connected: Bool { GCController.current?.extendedGamepad != nil }

    func poll() {
        guard let g = GCController.current?.extendedGamepad else {
            stick = .zero
            pressed = []
            down = []
            return
        }
        let s = CGPoint(x: CGFloat(g.leftThumbstick.xAxis.value), y: CGFloat(g.leftThumbstick.yAxis.value))
        let d = CGPoint(x: CGFloat(g.dpad.xAxis.value), y: CGFloat(g.dpad.yAxis.value))
        let v = s.length > 0.15 ? s : d
        stick = v.length > 1 ? v.normalized : v
        var now = Set<Key>()
        if g.buttonA.isPressed { now.insert(.a) }
        if g.buttonB.isPressed || g.leftShoulder.isPressed { now.insert(.b) }
        if g.buttonX.isPressed || g.rightTrigger.isPressed { now.insert(.x) }
        if g.buttonY.isPressed || g.rightShoulder.isPressed { now.insert(.y) }
        if g.buttonMenu.isPressed { now.insert(.menu) }
        if v.y > 0.6 { now.insert(.up) }
        if v.y < -0.6 { now.insert(.down) }
        if v.x < -0.6 { now.insert(.left) }
        if v.x > 0.6 { now.insert(.right) }
        pressed = now.subtracting(down)
        down = now
    }
}

extension BaseScene {
    /// Moves a highlight between the buttons on screen with the stick, and presses them with A.
    func steerMenu() {
        let pad = Gamepad.shared
        guard pad.connected else { return }
        var all: [Button] = []
        enumerateChildNodes(withName: "//*") { n, _ in
            if let b = n as? Button, b.enabled, visibleInTree(b) { all.append(b) }
        }
        let top = all.map { $0.priority }.max() ?? 0
        all.removeAll { $0.priority < top }
        if let f = focus, !all.contains(where: { $0 === f }) { focus = nil }
        for (key, dir) in [(Gamepad.Key.up, CGPoint(x: 0, y: 1)), (.down, CGPoint(x: 0, y: -1)), (.left, CGPoint(x: -1, y: 0)), (.right, CGPoint(x: 1, y: 0))]
        where pad.pressed.contains(key) {
            guard let f = focus else {
                focus = all.min { spot($0).length < spot($1).length }
                break
            }
            let from = spot(f)
            let next = all.filter { $0 !== f }.compactMap { b -> (Button, CGFloat)? in
                let d = spot(b) - from
                let along = d.x * dir.x + d.y * dir.y
                guard along > 8 else { return nil }
                return (b, along + 2.5 * abs(d.x * dir.y - d.y * dir.x))
            }.min { $0.1 < $1.1 }
            if let n = next { focus = n.0 }
            sfx(.ui, 0.3)
        }
        if pad.pressed.contains(.a) {
            if let f = focus {
                sfx(.ui, 0.6)
                f.onTap()
            } else {
                padConfirm()
            }
        }
    }

    private func spot(_ b: Button) -> CGPoint { b.parent.map { convert(b.position, from: $0) } ?? .zero }
}
