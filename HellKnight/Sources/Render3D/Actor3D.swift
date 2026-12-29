import RealityKit
import SpriteKit
import UIKit

/// Clips written by tools/assetgen/clips.py: per-joint rotations in model axes, plus a hip offset.
final class ClipSet {
    struct Raw: Decodable {
        struct Clip: Decodable {
            let frames: Int
            let duration: Float
            let loop: Bool
            let rot: [Float]
            let off: [Float]
        }
        let joints: [String]
        let root: String
        let clips: [String: Clip]
    }

    let raw: Raw
    private static var cache: [String: ClipSet] = [:]

    private init(_ r: Raw) { raw = r }

    static func get(_ name: String) -> ClipSet? {
        if let c = cache[name] { return c }
        guard let u = Bundle.main.url(forResource: name + ".anim", withExtension: "json"),
              let d = try? Data(contentsOf: u), let r = try? JSONDecoder().decode(Raw.self, from: d) else { return nil }
        let c = ClipSet(r)
        cache[name] = c
        return c
    }

    /// Samples a clip at phase 0...1.
    func sample(_ name: String, _ phase: Float, _ q: inout [simd_quatf], _ off: inout SIMD3<Float>) {
        guard let c = raw.clips[name] ?? raw.clips["idle"] else { return }
        let n = c.frames, J = raw.joints.count
        let x = c.loop ? (phase - floorf(phase)) * Float(n) : min(max(phase, 0), 1) * Float(n - 1)
        let i = min(n - 1, Int(x)), k = c.loop ? (i + 1) % n : min(n - 1, i + 1)
        let t = x - Float(i)
        for j in 0..<J {
            let a = (i * J + j) * 4, b = (k * J + j) * 4
            let va = SIMD4(c.rot[a], c.rot[a + 1], c.rot[a + 2], c.rot[a + 3])
            var vb = SIMD4(c.rot[b], c.rot[b + 1], c.rot[b + 2], c.rot[b + 3])
            if simd_dot(va, vb) < 0 { vb = -vb }
            q[j] = simd_quatf(vector: simd_normalize(va + (vb - va) * t))
        }
        let oa = SIMD3(c.off[i * 3], c.off[i * 3 + 1], c.off[i * 3 + 2]), ob = SIMD3(c.off[k * 3], c.off[k * 3 + 1], c.off[k * 3 + 2])
        off = oa + (ob - oa) * t
    }
}

/// A rigged character that follows a 2D node: position, true facing angle and the 2D animator's clock.
final class Actor3D {
    let entity = Entity()
    weak var owner: Enemy?
    var isPlayer = false
    var size: Float = 1
    var bulk: Float = 1
    var keepsGlow = false
    /// Height above the floor: falling into pits, wisps floating, bosses leaping.
    var lift: Float = 0

    private let model: ModelEntity
    /// Stands in for the body during colour flashes. Swapping the body's own materials doesn't reliably undo.
    private var twin: ModelEntity?
    private let flashBody: Entity
    private let clips: ClipSet
    private let rest: [Transform]
    private let restModel: [simd_quatf]       // each joint's rest rotation in model space
    private let parentModel: [simd_quatf]
    private let slot: [Int]                   // skeleton joint -> clip joint
    private let rootJoint: Int
    private var base: [any RealityKit.Material]
    private var yaw: Float
    private var clip = ""
    private var idleClock: Float = Float.random(in: 0...2)
    private var deathClock: Float = 0
    private var blend: Float = 1
    private var blendTime: Float = 0.07
    private var from: [simd_quatf], fromOff = SIMD3<Float>.zero
    private var cur: [simd_quatf], curOff = SIMD3<Float>.zero
    private var flash = -1
    private var flashColor = UIColor.white
    private var lastAlpha: Float = 1

    private static var templates: [String: Entity] = [:]

    /// Loads models ahead of the fight so nothing hitches mid-swing, and lets go of the ones this room can't use.
    static func preload(_ names: [String]) {
        for k in templates.keys where !names.contains(k) { templates[k] = nil }
        for n in names where templates[n] == nil {
            templates[n] = try? Entity.load(named: n)
            _ = ClipSet.get(n)
        }
    }

    static func skinned(_ e: Entity) -> ModelEntity? {
        if let m = e as? ModelEntity, !m.jointNames.isEmpty { return m }
        for c in e.children { if let m = skinned(c) { return m } }
        return nil
    }

    init?(_ name: String, yaw a: CGFloat) {
        if Actor3D.templates[name] == nil { Actor3D.templates[name] = try? Entity.load(named: name) }
        guard let t = Actor3D.templates[name], let cs = ClipSet.get(name) else { return nil }
        let body = t.clone(recursive: true)
        guard let m = Actor3D.skinned(body) else { return nil }
        model = m
        flashBody = t.clone(recursive: true)
        flashBody.isEnabled = false
        twin = Actor3D.skinned(flashBody)
        clips = cs
        yaw = Float(a)
        rest = m.jointTransforms
        base = m.model?.materials ?? []
        var byPath: [String: Int] = [:]
        for (i, p) in m.jointNames.enumerated() { byPath[p] = i }
        var rm: [simd_quatf] = [], pm: [simd_quatf] = [], sl: [Int] = []
        var r = 0
        for (i, p) in m.jointNames.enumerated() {
            let parts = p.split(separator: "/")
            let par = parts.count > 1 ? byPath[parts.dropLast().joined(separator: "/")] : nil
            let pq = par.map { rm[$0] } ?? simd_quatf(ix: 0, iy: 0, iz: 0, r: 1)
            pm.append(pq)
            rm.append(simd_normalize(pq * m.jointTransforms[i].rotation))
            // USD joint names can't contain dots: "uparm.L" arrives as "uparm_L".
            let leaf = String(parts.last ?? "")
            sl.append(cs.raw.joints.firstIndex { $0.replacingOccurrences(of: ".", with: "_") == leaf.replacingOccurrences(of: ".", with: "_") } ?? -1)
            if leaf == cs.raw.root { r = i }
        }
        restModel = rm
        parentModel = pm
        slot = sl
        rootJoint = r
        let id = [simd_quatf](repeating: simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), count: cs.raw.joints.count)
        from = id
        cur = id
        entity.addChild(body)
        entity.addChild(flashBody)
    }

    /// Recolours the glowing parts (wisps burn in their realm's colour).
    func ignite(_ c: UIColor, mask: String? = nil) {
        var map: PhysicallyBasedMaterial.Texture?
        if let m = mask {
            guard let t = Paint.glow(m, c) else { return }
            map = .init(t)
        }
        base = base.map { b in
            guard var p = b as? PhysicallyBasedMaterial else { return b }
            if let t = map {
                p.emissiveColor = .init(texture: t)
                return p
            }
            p.emissiveColor = .init(color: c, texture: p.emissiveColor.texture)
            p.emissiveIntensity = 1.5
            return p
        }
        model.model?.materials = base
    }

    func move(to g: CGPoint, yaw a: CGFloat, sharp: Bool, _ dt: Float) {
        var d = Float(a) - yaw
        while d > .pi { d -= 2 * .pi }
        while d < -.pi { d += 2 * .pi }
        yaw += d * (1 - expf(-dt * (sharp ? 45 : 16)))
        entity.position = Ground.p(g) + SIMD3(0, lift, 0)
        entity.orientation = simd_quatf(angle: yaw, axis: [0, 1, 0])
        entity.scale = SIMD3(repeating: size)
    }

    /// Mirrors the sprite's alpha and its colour flashes (hit white, windup red).
    func show(alpha: Float, tint s: SKSpriteNode, pulse: Bool = false, plain: Bool = false, status: UIColor? = nil) {
        if abs(alpha - lastAlpha) > 0.01 {
            lastAlpha = alpha
            if alpha > 0.985 { entity.components.remove(OpacityComponent.self) } else { entity.components.set(OpacityComponent(opacity: alpha)) }
        }
        let hit = plain ? 0 : Int(min(1, max(0, s.colorBlendFactor)) * 8)
        let f = plain ? 0 : max(pulse ? 5 : 0, hit, status == nil ? 0 : 2)
        let c = hit > 0 ? s.color : (pulse ? .white : status ?? .white)
        // Windups and burns redden the body but leave its own fire burning; bosses always keep theirs.
        let keep = keepsGlow || (hit == 0 && !pulse)
        guard f != flash || (f > 0 && c != flashColor) else { return }
        flash = f
        flashColor = c
        model.isEnabled = f == 0
        flashBody.isEnabled = f > 0
        guard f > 0 else { return }
        twin?.model?.materials = base.map { b in
            guard var p = b as? PhysicallyBasedMaterial else { return b }
            if keep {
                let k = CGFloat(f) / 8
                p.baseColor.tint = Paint.mix(.white, c, 0.35 + 0.5 * k)
                p.emissiveIntensity *= 1 + 1.2 * Float(k)
                return p
            }
            p.emissiveColor = .init(color: c)
            p.emissiveIntensity = Float(f) / 8 * 0.28
            return p
        }
    }

    /// The 2D animator owns timing, so hit-stop, attack speed and windups carry over exactly.
    func pose(_ a: Animator, alias: String?, dying: Float?, _ dt: Float) {
        var name = a.asked
        var phase = a.phase
        if let d = dying {
            name = "death"
            deathClock += dt
            phase = min(1, deathClock / d)
        } else if name.hasPrefix("attack"), let s = alias {
            name = s
        } else if name == "idle" {
            idleClock += dt
            phase = idleClock / (clips.raw.clips["idle"]?.duration ?? 2)
        }
        let restart = name == clip && !a.isLooping && dying == nil && phase < lastPhase
        lastPhase = phase
        if name != clip || restart {
            clip = name
            from = cur
            fromOff = curOff
            blend = 0
            // Attacks must connect at once: barely any blend in.
            blendTime = name.hasPrefix("attack") || name == "spin" ? 0.025 : (name == "dash" ? 0.04 : 0.10)
        }
        clips.sample(name, phase, &cur, &curOff)
        if blend < 1 {
            blend = min(1, blend + dt / blendTime)
            for j in cur.indices { cur[j] = simd_slerp(from[j], cur[j], blend) }
            curOff = fromOff + (curOff - fromOff) * blend
        }
        var out = rest
        for i in out.indices where slot[i] >= 0 {
            out[i].rotation = rest[i].rotation * restModel[i].inverse * cur[slot[i]] * restModel[i]
        }
        out[rootJoint].translation += parentModel[rootJoint].inverse.act(curOff)
        model.jointTransforms = out
        if flash > 0 { twin?.jointTransforms = out }
    }
    private var lastPhase: Float = 0

    /// A frozen, tinted copy for dash afterimages.
    func snapshot(_ c: UIColor) -> Entity {
        let e = entity.clone(recursive: true)
        if let m = Actor3D.skinned(e) {
            m.model?.materials = base.map { _ in UnlitMaterial(color: c) }
            m.jointTransforms = model.jointTransforms
            m.isEnabled = true
            if e.children.count > 1 { e.children[1].removeFromParent() }      // the flash copy
            m.components.set(DynamicLightShadowComponent(castsShadow: false))
        }
        return e
    }
}
