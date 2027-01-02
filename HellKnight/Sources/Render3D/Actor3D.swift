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
            /// Ground one cycle of a walk covers, for a body of size 1; 0 when the feet don't carry it.
            let stride: Float?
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
    /// Stand-ins for the body during colour flashes, one for each look, made the first time it is needed.
    /// A body that has been drawn never has its materials swapped: that doesn't reliably undo, and RealityKit's drawing
    /// thread has crashed reading a material's constants.
    private var twins: [String: (whole: Entity, skin: ModelEntity)] = [:]
    private var twin: (whole: Entity, skin: ModelEntity)?
    private let mold: Entity
    private let clips: ClipSet
    private let rest: [Transform]
    private let restModel: [simd_quatf]       // each joint's rest rotation in model space
    private let parentModel: [simd_quatf]
    private let slot: [Int]                   // skeleton joint -> clip joint
    private let rootJoint: Int
    private var base: [any RealityKit.Material]
    private var yaw: Float
    private var turning: Float = 0            // radians a second
    private var clip = ""
    private var idleClock: Float = Float.random(in: 0...2)
    private var deathClock: Float = 0
    private var cur: [simd_quatf], curOff = SIMD3<Float>.zero
    private var mixed: [simd_quatf], mixedOff = SIMD3<Float>.zero

    // Changing clips: what is left of the old pose rides on top of the new clip and dies away, keeping its momentum.
    private var last: [simd_quatf], lastOff = SIMD3<Float>.zero
    private var spin: [SIMD3<Float>]
    private var gap: [SIMD3<Float>], push: [SIMD3<Float>]
    private var gapOff = SIMD3<Float>.zero
    private var settle: Float = 0, sinceChange: Float = 10

    // Walking: legs turn with the ground covered, and idle melts into the walk as speed builds.
    private(set) var shown = CGPoint.zero
    private var placed = false
    private var covered: Float = 0
    private var pace: Float = 0
    private var gait = Float.random(in: 0...1)
    private var walking: Float = 0

    // Cloth, tails and the body's own weight: each link chases the body's speed a little later than the one before.
    private var chase = [SIMD2<Float>](repeating: .zero, count: 4), chaseV = [SIMD2<Float>](repeating: .zero, count: 4)
    private var heft = SIMD2<Float>.zero, heftV = SIMD2<Float>.zero
    private var body = SIMD2<Float>.zero
    private let legs: [Int]
    private let loose: [(joint: Int, link: Int, tail: Bool, gain: Float)]
    private var flash = -1
    private var flashColor = UIColor.white
    private var lastAlpha: Float = 1

    private static var templates: [String: Entity] = [:]

    /// Loads models ahead of the fight so nothing hitches mid-swing, and lets go of the ones this room can't use.
    /// Holding on to recent rooms' models would shorten the wait at a door, but RealityKit's drawing thread then reads
    /// freed materials: the game crashed in 7 of about 13 robot games that did it, and in none of 7 that did not.
    /// `edge` is the colour bodies burn away in.
    static func preload(_ names: [String], edge: SIMD3<Float>) {
        for (n, t) in templates where !names.contains(n) {
            Stage3D.shared?.keep(t)
            templates[n] = nil
        }
        for n in names where templates[n] == nil {
            templates[n] = try? Entity.load(named: n)
            _ = ClipSet.get(n)
        }
        for t in ashes.values { Stage3D.shared?.keep(t) }
        ashes = [:]
        // The flame-bodied ones are lit by the game and simply go out.
        for n in names where !n.hasPrefix("knight") && n != "wisp" && n != "totem" {
            guard let e = templates[n]?.clone(recursive: true), let m = skinned(e), let own = m.model?.materials,
                  let burning = Living.dissolving(own, edge: edge) else { continue }
            m.model?.materials = burning
            ashes[n] = e
        }
    }
    /// A second copy of each body whose surface can burn away, made while the room loads.
    private static var ashes: [String: Entity] = [:]
    static func extras() -> [Entity] {
        ashes.values.map { let e = $0.clone(recursive: true); e.scale = SIMD3(repeating: 0.002); return e }
    }

    static func skinned(_ e: Entity) -> ModelEntity? {
        if let m = e as? ModelEntity, !m.jointNames.isEmpty { return m }
        for c in e.children { if let m = skinned(c) { return m } }
        return nil
    }

    init?(_ name: String, yaw a: CGFloat) {
        if Actor3D.templates[name] == nil {
            Actor3D.templates[name] = try? Entity.load(named: name)
        }
        guard let t = Actor3D.templates[name], let cs = ClipSet.get(name) else { return nil }
        let body = t.clone(recursive: true)
        guard let m = Actor3D.skinned(body) else { return nil }
        model = m
        mold = t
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
        cur = id
        mixed = id
        last = id
        let none = [SIMD3<Float>](repeating: .zero, count: id.count)
        spin = none
        gap = none
        push = none
        let flame = name == "wisp"
        legs = cs.raw.joints.indices.filter { i in ["thigh", "shin", "foot", "hip.", "knee"].contains { cs.raw.joints[i].hasPrefix($0) } }
        loose = cs.raw.joints.enumerated().compactMap { (i, j) -> (joint: Int, link: Int, tail: Bool, gain: Float)? in
            let n = Int(String(j.last ?? "0")) ?? 0
            for (stem, tail, gain) in [("cape", false, 1), ("robe", false, 0.8), ("veil", false, 1), ("tabard", false, 1), ("tail", true, flame ? -1.6 : 0.8)] as [(String, Bool, Float)] where j.hasPrefix(stem) {
                return (i, min(3, max(0, n - 1)), tail && !flame, gain)
            }
            if j.hasPrefix("ten") { return (i, 1, false, 0.8) }
            if j.hasPrefix("tip") { return (i, 2, false, 0.9) }
            return nil
        }
        entity.addChild(body)
        if let a = Actor3D.ashes[name]?.clone(recursive: true), let s = Actor3D.skinned(a) {
            a.isEnabled = false
            entity.addChild(a)
            ash = (a, s)
        }
    }

    private var ash: (whole: Entity, skin: ModelEntity)?
    private var gone: Float = 0
    private var coming: Float = 0
    private var burning = false
    /// Keeps a body part burnt, for pictures.
    var held: Float?

    /// The body draws itself together as it appears. It can hurt and be hurt from the first frame, so this is quick.
    func arrive() { if ash != nil { coming = 0.35; gone = 1 } }

    /// `over`: how long the dead body has, in seconds; nil while it lives.
    func fade(_ over: Float?, _ dt: Float) {
        if let o = over {
            gone = max(0, min(1, (deathClock / o - 0.42) / 0.55))
        } else {
            coming = max(0, coming - dt)
            gone = coming / 0.35
        }
        if let h = held { gone = h }
        guard let a = ash, burning != (gone > 0.002) else { return }
        burning.toggle()
        if burning {
            twin?.whole.isEnabled = false
            a.skin.jointTransforms = model.jointTransforms
            model.isEnabled = false
            entity.components.remove(OpacityComponent.self)
            lastAlpha = 1
        } else {
            twin = nil
            flash = 0
            model.isEnabled = true
        }
        a.whole.isEnabled = burning
    }

    /// Burns a model's glow map, kept as a grey mask, in a colour of the game's choosing.
    func ignite(_ c: UIColor, mask: String, hot: CGFloat = 0) {
        guard let t = Paint.glow(mask, c, hot: hot) else { return }
        base = base.map { b in
            guard var p = b as? PhysicallyBasedMaterial else { return b }
            p.emissiveColor = .init(texture: .init(t))
            if hot > 0 { p.emissiveIntensity = 1.2 }
            return p
        }
        model.model?.materials = base
    }

    func move(to g: CGPoint, yaw a: CGFloat, sharp: Bool, _ dt: Float) {
        if !placed {
            placed = true
            shown = g
            yaw = Float(a)
        }
        // Foes shouldering past each other are nudged every frame; the eye gets the smooth version of that path.
        let was = shown
        let far = g.distance(to: shown)
        if isPlayer || far > 90 || dt <= 0 {
            shown = g
        } else {
            shown = shown + (g - shown) * CGFloat(1 - expf(-dt * (30 + 0.12 * Float(far) / dt)))
        }
        var d = Float(a) - yaw
        while d > .pi { d -= 2 * .pi }
        while d < -.pi { d += 2 * .pi }
        let before = yaw
        if sharp {
            yaw += d * (1 - expf(-dt * 45))
            turning = 0
        } else {
            let w: Float = isPlayer ? 24 : 13
            let h = min(dt, 0.034)
            turning += (d * w * w - 2 * w * turning) * h
            yaw += turning * h
        }
        if dt > 0 {
            let step = SIMD2(Float(shown.x - was.x), Float(shown.y - was.y)) * Ground.scale
            let fwd = SIMD2(cosf(yaw), sinf(yaw)), left = SIMD2(-sinf(yaw), cosf(yaw))
            let jump = far > 90
            let along = jump ? 0 : simd_dot(step, fwd), side = jump ? 0 : simd_dot(step, left)
            // Backing away turns the legs backwards; a sidestep still takes steps.
            covered = along + 0.6 * abs(side)
            pace += (simd_length(SIMD2(along, side)) / dt - pace) * (1 - expf(-dt * 14))
            body += (SIMD2(along, side) / dt - body) * (1 - expf(-dt * 30))
            sway(turn: jump ? 0 : (yaw - before) / dt, dt)
        }
        entity.position = Ground.p(shown) + SIMD3(0, lift, 0)
        let lean = max(-0.11, min(0.11, heft.x * 0.020)), bank = max(-0.09, min(0.09, heft.y * 0.018))
        entity.orientation = simd_quatf(angle: yaw, axis: [0, 1, 0]) * simd_quatf(angle: lean, axis: [0, 0, -1]) * simd_quatf(angle: -bank, axis: [1, 0, 0])
        // Living.metal reads how far a body has burnt from this squash; 3% is too little to see.
        entity.scale = SIMD3(1, 1 - 0.03 * (burning ? gone : 0), 1) * size
    }

    private func sway(turn: Float, _ dt: Float) {
        var h = dt
        while h > 0 {           // short steps keep the springs steady at any frame rate
            let k = min(h, 1 / 120)
            h -= k
            var goal = body
            goal.y -= max(-9, min(9, turn)) * 0.35
            for i in 0..<4 {
                let w = [13, 10, 8, 6.5][i] as Float
                chaseV[i] += ((goal - chase[i]) * w * w - chaseV[i] * 0.7 * w) * k
                chase[i] += chaseV[i] * k
            }
            heftV += ((body - heft) * 100 - heftV * 13) * k
            heft += heftV * k
        }
    }

    /// How far a link of cloth trails behind the body, in radians: x swings it back, y to the right.
    private func trail(_ link: Int) -> SIMD2<Float> {
        let t = (body - chase[link]) * 0.075
        return SIMD2(max(-0.22, min(0.6, t.x)), max(-0.5, min(0.5, t.y)))
    }

    /// Mirrors the sprite's alpha and its colour flashes (hit white, windup red).
    func show(alpha: Float, tint s: SKSpriteNode, pulse: Bool = false, plain: Bool = false, status: UIColor? = nil) {
        if burning { return }
        if abs(alpha - lastAlpha) > 0.01 {
            lastAlpha = alpha
            if alpha > 0.985 { entity.components.remove(OpacityComponent.self) } else { entity.components.set(OpacityComponent(opacity: alpha)) }
        }
        // Three strengths are enough to read as a fade, and keep the number of looks small.
        let blend = min(1, max(0, s.colorBlendFactor))
        let hit = plain || blend < 0.125 ? 0 : (blend < 0.42 ? 2 : (blend < 0.8 ? 5 : 8))
        var f = plain ? 0 : max(pulse ? 5 : 0, hit, status == nil ? 0 : 2)
        if Settings.calmFlashes { f = min(f, 2) }
        let c = hit > 0 ? s.color : (pulse ? .white : status ?? .white)
        // Windups and burns redden the body but leave its own fire burning; bosses always keep theirs.
        let keep = keepsGlow || (hit == 0 && !pulse)
        guard f != flash || (f > 0 && c != flashColor) else { return }
        flash = f
        flashColor = c
        twin?.whole.isEnabled = false
        twin = f > 0 ? look(c, f, keep: keep) : nil
        twin?.skin.jointTransforms = model.jointTransforms
        twin?.whole.isEnabled = true
        model.isEnabled = twin == nil
    }

    private func look(_ c: UIColor, _ f: Int, keep: Bool) -> (whole: Entity, skin: ModelEntity)? {
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
        c.getRed(&r, green: &g, blue: &b, alpha: &a)
        let key = "\(f) \(keep) \(Int(r * 32)) \(Int(g * 32)) \(Int(b * 32))"
        if let t = twins[key] { return t }
        let whole = mold.clone(recursive: true)
        guard let skin = Actor3D.skinned(whole) else { return nil }
        let k = CGFloat(f) / 8
        skin.model?.materials = base.map { b in
            guard var p = b as? PhysicallyBasedMaterial else { return b }
            if keep {
                p.baseColor.tint = Paint.mix(.white, c, 0.35 + 0.5 * k)
                p.emissiveIntensity *= 1 + 1.2 * Float(k)
                return p
            }
            // The colour is added on top of the texture, so a dim one lights the body up without wiping out its detail.
            // Its strength has to be in the colour: a low emissiveIntensity still came out solid white.
            p.emissiveColor.color = Paint.mix(.black, c, 0.42 * k)
            return p
        }
        whole.isEnabled = false
        entity.addChild(whole)
        twins[key] = (whole, skin)
        return (whole, skin)
    }

    /// The 2D animator owns timing, so hit-stop, attack speed and windups carry over exactly.
    func pose(_ a: Animator?, alias: String?, dying: Float?, _ dt: Float) {
        var name = a?.asked ?? "idle"
        var phase = a?.phase ?? 0
        if let d = dying {
            name = "death"
            deathClock += dt
            phase = min(1, deathClock / d)
        } else if name.hasPrefix("attack"), let s = alias {
            name = s
        } else if name == "idle" {
            idleClock += dt
        }
        // Idle and walk are one state, mixed by speed, so there is never a switch between them to see.
        let calm = dying == nil && (name == "idle" || name == "run")
        let key = calm ? "calm" : name
        let loops = a?.isLooping ?? true
        let restart = key == clip && !calm && !loops && dying == nil && phase < lastPhase
        lastPhase = phase
        let fresh = key != clip || restart
        if fresh { clip = key }

        // A swing on the move keeps the legs running underneath it.
        let striding = isPlayer && !calm && dying == nil && name != "dash" && name != "spin"
        let run = clips.raw.clips[calm || striding ? "run" : name]
        let stride = (run?.stride ?? 0) * size
        if stride > 0 {
            gait += max(-3.2 * dt, min(3.2 * dt, covered / stride))
        } else {
            gait += dt / max(0.1, run?.duration ?? 1)
        }
        if gait < 0 { gait += 64 }
        if calm {
            // A foe held still by a hit or a wind-up is not walking, whatever pushed it.
            let to = max(0, min(1, (pace - 0.15) / 1.1))
            walking += (to - walking) * (1 - expf(-dt * 13))
            clips.sample("idle", idleClock / (clips.raw.clips["idle"]?.duration ?? 2), &cur, &curOff)
            if name != "idle" { idleClock += dt }
            if walking > 0.01 {
                clips.sample("run", gait, &mixed, &mixedOff)
                for j in cur.indices { cur[j] = simd_slerp(cur[j], mixed[j], walking) }
                curOff += (mixedOff - curOff) * walking
            }
        } else {
            clips.sample(name, loops && dying == nil && stride > 0 && !striding ? gait : phase, &cur, &curOff)
            let to = striding ? max(0, min(0.85, (pace - 0.6) / 1.4)) : 0
            walking += (to - walking) * (1 - expf(-dt * 13))
            if striding && walking > 0.01 {
                clips.sample("run", gait, &mixed, &mixedOff)
                for j in legs { cur[j] = simd_slerp(cur[j], mixed[j], walking) }
                curOff += (mixedOff - curOff) * walking
            }
        }

        if fresh {
            // Attacks must connect at once: the old pose is gone in a few frames.
            settle = name.hasPrefix("attack") || name == "spin" || name == "hurl" ? 58 : (name == "dash" || name == "hurt" ? 42 : 20)
            sinceChange = 0
            for j in cur.indices {
                gap[j] = Actor3D.turn(last[j] * cur[j].inverse)
                push[j] = spin[j] + gap[j] * settle
            }
            gapOff = lastOff - curOff
        }
        if sinceChange * settle < 9 {
            let fade = expf(-sinceChange * settle)
            for j in cur.indices {
                let v = (gap[j] + push[j] * sinceChange) * fade
                let angle = simd_length(v)
                if angle > 0.0005 { cur[j] = simd_quatf(angle: angle, axis: v / angle) * cur[j] }
            }
            curOff += gapOff * (1 + settle * sinceChange) * fade
        }
        sinceChange += dt
        if dt > 0.001 {
            for j in cur.indices {
                let v = Actor3D.turn(cur[j] * last[j].inverse) / dt
                let speed = simd_length(v)
                spin[j] = speed > 10 ? v * (10 / speed) : v
            }
        }
        last = cur
        lastOff = curOff
        if dying == nil {
            for l in loose {
                let t = trail(l.link) * l.gain
                let back = simd_quatf(angle: t.x, axis: [0, 0, -1])
                let side = l.tail ? simd_quatf(angle: t.y, axis: [0, 1, 0]) : simd_quatf(angle: -t.y, axis: [1, 0, 0])
                cur[l.joint] = back * side * cur[l.joint]
            }
        }
        var out = rest
        for i in out.indices where slot[i] >= 0 {
            out[i].rotation = rest[i].rotation * restModel[i].inverse * cur[slot[i]] * restModel[i]
        }
        out[rootJoint].translation += parentModel[rootJoint].inverse.act(curOff)
        model.jointTransforms = out
        twin?.skin.jointTransforms = out
        if burning { ash?.skin.jointTransforms = out }
    }
    private var lastPhase: Float = 0

    /// A rotation as axis times angle, the short way round.
    private static func turn(_ q: simd_quatf) -> SIMD3<Float> {
        let v = q.real < 0 ? -q.vector : q.vector
        let im = SIMD3(v.x, v.y, v.z)
        let s = simd_length(im)
        return s < 1e-5 ? .zero : im / s * (2 * atan2f(s, v.w))
    }

    /// A frozen, tinted copy for dash afterimages.
    func snapshot(_ c: UIColor) -> Entity {
        let e = entity.clone(recursive: true)
        if let m = Actor3D.skinned(e) {
            m.model?.materials = base.map { _ in UnlitMaterial(color: c) }
            m.jointTransforms = model.jointTransforms
            m.isEnabled = true
            for t in Array(e.children).dropFirst() { t.removeFromParent() }      // the flash copies
            m.components.set(DynamicLightShadowComponent(castsShadow: false))
        }
        return e
    }
}
