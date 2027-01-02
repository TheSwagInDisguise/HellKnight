import Combine
import RealityKit
import SpriteKit
import UIKit

enum RenderMode {
    /// The switch on the title screen, or `-renderer 2d|3d` on launch. 3D unless the player picked 2D.
    static var is3D: Bool {
        get { UserDefaults.standard.string(forKey: "renderer") != "2d" }
        set { UserDefaults.standard.set(newValue ? "3d" : "2d", forKey: "renderer") }
    }
    /// Frame rate and memory at the bottom of the screen, for testing on a phone.
    static var showsStats: Bool {
        get { UserDefaults.standard.bool(forKey: "stats") }
        set { UserDefaults.standard.set(newValue, forKey: "stats") }
    }
}

/// A light-map sprite that also knows where it stands on the ground, so the 3D view can light from it.
final class GroundLight: SKSpriteNode {
    var ground = CGPoint.zero
    var height: CGFloat = 40
    var radius: CGFloat = 100
    /// Fires waver gently in the 3D view, whatever pace the flat picture flickers at.
    var wavers = false
    var steady: CGFloat = -1
}

/// Ground plane (x, y) + height -> RealityKit (x, up, -y). The one place the two spaces meet.
enum Ground {
    static let scale: Float = 0.02
    /// Uprights look 13% shorter from 30 degrees; 2D heights were drawn unforeshortened.
    static let upright: CGFloat = 1 / 0.8660254

    static func p(_ g: CGPoint, _ h: CGFloat = 0) -> SIMD3<Float> {
        SIMD3(Float(g.x), Float(h), -Float(g.y)) * scale
    }
    static func yaw(_ a: CGFloat) -> simd_quatf { simd_quatf(angle: Float(a), axis: [0, 1, 0]) }
}

/// The 3D world under the SpriteKit HUD. It only ever reads game state.
final class Stage3D {
    static var shared: Stage3D?

    let view: ARView
    let fx = PostFX()
    private let root = AnchorEntity(world: .zero)
    private let roomRoot = Entity()
    private let actorRoot = Entity()
    private let camera = PerspectiveCamera()
    private let sun = DirectionalLight()
    /// Low, from beyond the far corner and without shadows: it draws a bright edge round everyone in the room.
    private let rim = DirectionalLight()
    private var pool: [PointLight] = []

    // Camera, kept here so labels use exactly the same projection as the picture.
    private let fov: Float = 25
    private var eye = SIMD3<Float>.zero
    private let fwd = simd_normalize(SIMD3<Float>(0.8660254 * 0.70710678, -0.5, -0.8660254 * 0.70710678))
    private let right = SIMD3<Float>(0.70710678, 0, 0.70710678)
    private var up: SIMD3<Float> { simd_cross(right, fwd) }
    private var dist: Float = 24
    private var camScene = CGPoint.zero

    private var actors: [ObjectIdentifier: Actor3D] = [:]
    private var boards: [Board] = []
    private var flats: [Flat] = []
    private var shots: [ObjectIdentifier: (node: Projectile, e: Entity)] = [:]
    private var overlays: [(node: SKNode, ground: () -> CGPoint, height: CGFloat, alive: () -> Bool, label: Bool)] = []
    private var fades: [(pos: CGPoint, e: Entity, a: Float)] = []
    private var flames: [(e: Entity, phase: Float, size: Float)] = []
    private var hearths: [(pos: CGPoint, height: CGFloat, size: Float)] = []
    private var urns: [(node: Breakable, e: Entity)] = []
    private var gates: [(door: Door, bars: Entity, lift: Float)] = []
    private var spikeSet: [(trap: SpikeTrap, e: Entity, warn: ModelEntity, h: Float)] = []
    private var ghosts: [(e: Entity, t: Float)] = []
    private var clock: Float = 0

    init(frame: CGRect) {
        view = ARView(frame: frame, cameraMode: .nonAR, automaticallyConfigureSession: false)
        view.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        view.isUserInteractionEnabled = false
        view.environment.background = .color(.black)
        fx.install(on: view)
        view.scene.addAnchor(root)
        root.addChild(roomRoot)
        root.addChild(actorRoot)
        camera.camera.fieldOfViewInDegrees = fov
        root.addChild(camera)
        sun.shadow = DirectionalLightComponent.Shadow(maximumDistance: 42, depthBias: 2.5)
        sun.look(at: .zero, from: [-3.2, 6, 1.6], relativeTo: nil)
        root.addChild(sun)
        // Nearly level: from 27 degrees up it stood exactly opposite the camera, and every paving stone mirrored it.
        rim.look(at: .zero, from: [4.5, 1.5, -4.5], relativeTo: nil)
        root.addChild(rim)
        for _ in 0..<6 {
            let l = PointLight()
            l.light.intensity = 0
            root.addChild(l)
            pool.append(l)
        }
        Paint.prepare { [weak self] in
            guard let s = self, let p = Sparks() else { return }
            s.root.addChild(p.root)
            s.sparks = p
        }
        // How often RealityKit really draws, measured over its first two busy seconds.
        beat = view.scene.subscribe(to: SceneEvents.Update.self) { [weak self] ev in
            guard let s = self else { return }
            s.calmFrames = ev.deltaTime < 0.1 ? s.calmFrames + 1 : 0
            s.drawn += 1
            // A stall while a chamber loads says nothing about the pace the phone can keep.
            guard s.beats >= 0, ev.deltaTime < 0.1 else { return }
            s.beats += 1
            s.beatTime += ev.deltaTime
            guard s.beatTime >= 2 else { return }
            let fps = Double(s.beats) / s.beatTime
            s.beats = -1
            NSLog("CHECK 3D draws at %d a second", Int(fps))
            DispatchQueue.main.async { s.onPace?(fps) }
        }
    }
    var onPace: ((Double) -> Void)?
    private var beat: Cancellable?
    private var beats = 0, beatTime = 0.0

    /// A new chamber's meshes and shaders reach the graphics chip a little after they are made. The screen stays dark
    /// until a few frames in a row have gone by without a stall, or until `builtAt` is too long ago to wait any more.
    private var calmFrames = 0
    private(set) var resetAt = 0.0, builtAt = 0.0
    var isDrawn: Bool { (chunks.isEmpty && calmFrames >= 6) || (chunks.isEmpty && CACurrentMediaTime() - builtAt > 1.5) || CACurrentMediaTime() - resetAt > 8 }

    // MARK: Letting go

    /// RealityKit draws on its own thread, a frame or more behind. Whatever leaves the scene is kept until that thread
    /// must be done with it. `-grave n` sets how many frames; `-hush 1` also keeps effects out of the shadow map.
    private static let graceFrames = UserDefaults.standard.object(forKey: "grave") == nil ? 30 : UserDefaults.standard.integer(forKey: "grave")
    private static let hush = UserDefaults.standard.bool(forKey: "hush")
    private var graves: [(thing: AnyObject, until: Int)] = []
    private var drawn = 0

    func bury(_ e: Entity, _ also: AnyObject? = nil) {
        e.removeFromParent()
        keep(e)
        if let a = also { keep(a) }
    }

    func keep(_ thing: AnyObject) {
        if Stage3D.graceFrames > 0 { graves.append((thing, drawn + Stage3D.graceFrames)) }
    }

    /// Glows, slashes and floor marks have no business in the shadow map.
    static func unshadowed(_ m: ModelEntity) {
        if hush { m.components.set(DynamicLightShadowComponent(castsShadow: false)) }
    }

    // MARK: Room lifecycle

    static let bosses = ["gorrath", "vexis", "malphor"]
    static func knight(_ w: WeaponKind) -> String { ["knight", "knight_pike", "knight_fists"][w.rawValue] }

    func reset(_ pal: Palette, depth: Int, weapon: WeaponKind, foes: Set<EnemyKind>) {
        for c in Array(roomRoot.children) { bury(c) }
        for c in Array(actorRoot.children) { bury(c) }
        actors.values.forEach(keep)
        actors = [:]; boards = []; flats = []; shots = [:]; overlays = []; fades = []; flames = []
        urns = []; gates = []; spikeSet = []; ghosts = []; chunks = [:]; auras = []; hearths = []; vents = []
        calmFrames = 0
        resetAt = CACurrentMediaTime()
        Kit.load(depth)
        Living.load(min(max(depth, 0), 2))
        sparks?.clear()
        // The champion's helpers come along with it.
        var all = foes
        let helpers: [EnemyKind] = [.hound, .crawler, .stalker]
        if foes.contains(.champion) { all.insert(helpers[min(depth, 2)]) }
        var names = [Stage3D.knight(weapon)]
        for k in all { names.append(Stage3D.model(k, min(max(depth, 0), 2))) }
        let fire = Look.of(depth).fire
        Actor3D.preload(names, edge: SIMD3(fire.x, fire.y, fire.z))
        rehearsal.forEach { bury($0) }
        rehearsal = Actor3D.extras()
        for e in rehearsal { actorRoot.addChild(e) }
        view.environment.background = .color(pal.bg)
        view.environment.lighting.resource = Paint.ambient(depth)
        look = Look.of(depth)
        view.environment.lighting.intensityExponent = Look.on("sky") ? look.skyPower : -8      // in stops
        sun.light.color = look.sun
        sun.light.intensity = look.sunPower
        rim.light.color = look.rim
        dress()
    }

    private var look = Look.of(0)
    /// Particles; nil if this device can't make them, and then the flat sprites do the job.
    private(set) var sparks: Sparks?

    /// The parts that depend on the quality setting. Only lights and post-processing, never a material.
    private func dress() {
        rim.light.intensity = Look.on("rim") && !Look.low ? look.rimPower : 0
        let grade = Look.on("grade")
        fx.params = PostFX.Params(tint: grade ? look.tint : SIMD4(1, 1, 1, 1), threshold: look.bloomFrom,
                                  bloom: Look.on("bloom") && !Look.low ? look.bloom : 0,
                                  vignette: grade ? look.vignette : 0, contrast: grade ? look.contrast : 0)
        // Off unless asked for with `-fx.fog 1`: the simulator has no depth to read, so nobody has seen it working yet.
        fx.params.fog = SIMD4(look.fog, UserDefaults.standard.bool(forKey: "fx.fog") && !Look.low ? look.fogPower : 0)
        fx.params.box = box
    }

    @discardableResult
    func place(_ piece: String, at g: CGPoint, yaw: CGFloat = 0, height: CGFloat = 0, scale: Float = 1) -> Entity {
        let e = Kit.piece(piece)
        e.position = Ground.p(g, height)
        e.orientation = Ground.yaw(yaw)
        if scale != 1 { e.scale = SIMD3(repeating: scale) }
        roomRoot.addChild(e)
        return e
    }

    /// A piece that never moves or fades; joined with its neighbours before the first frame.
    func fixed(_ piece: String, at g: CGPoint, yaw: CGFloat = 0, height: CGFloat = 0) {
        let flat = piece.hasPrefix("floor") || piece.hasPrefix("cell") || ["crack", "worn", "wet", "trim", "corner", "emblem", "lava", "ledge", "pitwall"].contains(piece)
        let props = ["sconce", "banner", "spikeplate", "bones", "rubble", "candles", "carpet", "brazier", "fountain", "altar", "pedestal", "shards"].contains(piece)
        let span = Room.cs * 7
        // Pools get a surface of their own, so they can't share a mesh with stone.
        let pool = piece == "lava" && Living.lava != nil
        let key = "\(Int(floor(g.x / span)))|\(Int(floor(g.y / span)))|\(flat)|\(props)|\(pool)"
        let at = Transform(scale: .one, rotation: Ground.yaw(yaw), translation: Ground.p(g, height)).matrix
        chunks[key, default: []].append((piece, at))
    }
    private var chunks: [String: [(piece: String, at: float4x4)]] = [:]

    private func joinChunks() {
        guard !chunks.isEmpty else { return }
        calmFrames = 0
        for (k, items) in chunks {
            guard let m = Kit.merged(items) else { continue }
            // Floors only receive shadows; drawing them into the shadow map would be wasted work.
            let marks = k.split(separator: "|")     // column, row, floor, prop, pool
            if marks[4] == "true", let l = Living.lava { m.model?.materials = [l] }
            if marks[2] == "true" { m.components.set(DynamicLightShadowComponent(castsShadow: false)) }
            roomRoot.addChild(m)
        }
        chunks = [:]
        builtAt = CACurrentMediaTime()
    }

    private var box = SIMD4<Float>.zero

    /// Broken arches, pillars, chains and falls in the dark beyond the room. Joined into one mesh, lit but casting nothing.
    private func buildScenery(_ room: Room, hash: (Int, Int) -> Int) {
        let b = room.bounds
        let lo = Ground.p(CGPoint(x: b.minX, y: b.maxY)), hi = Ground.p(CGPoint(x: b.maxX, y: b.minY))
        box = SIMD4(lo.x, lo.z, hi.x, hi.z)
        fx.params.box = box
        guard Look.on("scenery"), !Look.low else { return }
        func dice(_ i: Int, _ k: Int) -> CGFloat { CGFloat(hash(i * 13 + 5, k * 7 + 11) % 1000) / 1000 }
        var items: [(piece: String, at: float4x4)] = []
        func put(_ piece: String, _ g: CGPoint, _ y: Float, _ yaw: CGFloat, _ s: Float) {
            var at = Ground.p(g)
            at.y = y
            items.append((piece, Transform(scale: SIMD3(repeating: s), rotation: Ground.yaw(yaw), translation: at).matrix))
        }
        // Behind the back walls: tall things, their feet lost in the mist.
        for side in 0..<2 {
            let long = side == 0 ? b.width : b.height
            var t = -120 + dice(side, 1) * 90
            var i = 0
            while t < long + 200 {
                let out = 190 + dice(i, side + 2) * 330
                let g = side == 0 ? CGPoint(x: b.minX + t, y: b.maxY + out) : CGPoint(x: b.maxX + out, y: b.maxY - t)
                let kind = Int(dice(i, side + 4) * 5)
                let turn: CGFloat = side == 0 ? 0 : .pi / 2
                if kind == 0 { put("farchain", g, Float(-1 + dice(i, 9) * 2), 0, 0.9) }
                else { put(["fararch", "farpillar", "farbroken", "farstump"][kind - 1], g, Float(-6.5 + dice(i, 8) * 1.5), turn, 1) }
                t += 230 + dice(i, side + 6) * 170
                i += 1
            }
        }
        // On the camera's side everything stays well below the floor, so it can never cover the fight.
        for side in 0..<2 {
            let long = side == 0 ? b.width : b.height
            var t = dice(side, 21) * 120
            var i = 0
            while t < long + 60 {
                let out = 130 + dice(i, side + 22) * 320
                let g = side == 0 ? CGPoint(x: b.minX + t, y: b.minY - out) : CGPoint(x: b.minX - out, y: b.minY + t)
                let rock = dice(i, side + 24) < 0.45
                put(rock ? "farrock" : "farstump", g, rock ? Float(-6.2 + dice(i, 26)) : -11, dice(i, 27) * 6, 1)
                t += 210 + dice(i, side + 28) * 190
                i += 1
            }
        }
        if let m = Kit.merged(items) {
            m.components.set(DynamicLightShadowComponent(castsShadow: false))
            roomRoot.addChild(m)
        }
        // One or two falls pour down behind the walls.
        if let lava = Living.lava {
            for i in 0..<(1 + hash(1, 9) % 2) {
                let w = Float(1.3 + dice(i, 31))
                let m = ModelEntity(mesh: .generateBox(size: SIMD3(w, 16, 0.3)), materials: [lava])
                let g = i == 0 ? CGPoint(x: b.minX + b.width * (0.15 + 0.6 * dice(0, 32)), y: b.maxY + 420) : CGPoint(x: b.maxX + 420, y: b.maxY - b.height * (0.15 + 0.6 * dice(1, 33)))
                m.position = Ground.p(g) + SIMD3(0, -2.5, 0)
                m.orientation = Ground.yaw(i == 0 ? 0 : .pi / 2)
                m.components.set(DynamicLightShadowComponent(castsShadow: false))
                roomRoot.addChild(m)
            }
        }
    }

    /// Where the floor carries an emblem; nothing else is drawn on top of those.
    private(set) var emblems: [CGPoint] = []

    /// Floor, pits, lava, blocks and outer ledges, straight from the same cells the game collides with.
    func buildFloor(_ room: Room, hash: (Int, Int) -> Int) {
        let paved: (Int, Int) -> Bool = { c, r in
            let k = room.cell(c, r)
            return k == .floor || k == .block || k == .spikes
        }
        let quarter = CGFloat.pi / 2
        buildScenery(room, hash: hash)
        let plan = FloorPlan(room, look: look, hash: hash)
        emblems = plan.emblems
        for r in stride(from: 0, to: room.rows, by: 2) {
            for c in stride(from: 0, to: room.cols, by: 2) {
                let cells = [(c, r), (c + 1, r), (c, r + 1), (c + 1, r + 1)]
                if let t = plan.tiles[FloorPlan.key(c, r)] {
                    let q = room.cellRect(c, r)
                    fixed(t.piece, at: CGPoint(x: q.maxX, y: q.maxY), yaw: CGFloat(t.turn) * quarter)
                } else {
                    for (cc, rr) in cells where paved(cc, rr) {
                        let h = hash(cc, rr)
                        fixed(Look.on("variants") && h % 100 < look.cracked * 2 ? "cell1" : "cell0", at: room.center(cc, rr), yaw: CGFloat(h / 2 % 4) * quarter)
                    }
                }
            }
        }
        for r in 0..<room.rows {
            for c in 0..<room.cols {
                let k = room.cell(c, r)
                if k == .void { continue }
                let q = room.cellRect(c, r), m = room.center(c, r)
                let north = CGPoint(x: q.midX, y: q.maxY), south = CGPoint(x: q.midX, y: q.minY)
                let east = CGPoint(x: q.maxX, y: q.midY), west = CGPoint(x: q.minX, y: q.midY)
                switch k {
                case .block:
                    let e = place("block", at: m, yaw: CGFloat(hash(c, r) % 4) * quarter)
                    fades.append((m, e, 1))
                case .lava:
                    fixed("lava", at: m, yaw: CGFloat(hash(c, r) % 4) * quarter)
                    vents.append(m)
                    if room.cell(c, r + 1) != .lava { fixed("kerb", at: north) }
                    if room.cell(c, r - 1) != .lava { fixed("kerb", at: south, yaw: .pi) }
                    if room.cell(c + 1, r) != .lava { fixed("kerb", at: east, yaw: -quarter) }
                    if room.cell(c - 1, r) != .lava { fixed("kerb", at: west, yaw: quarter) }
                case .pit:
                    if room.cell(c, r + 1) != .pit { fixed("pitwall", at: north) }
                    if room.cell(c + 1, r) != .pit { fixed("pitwall", at: east, yaw: -quarter) }
                default:
                    break
                }
                if k != .pit {
                    if room.cell(c, r - 1) == .void { fixed("ledge", at: south) }
                    if room.cell(c - 1, r) == .void { fixed("ledge", at: west, yaw: -quarter) }
                }
            }
        }
    }

    func addSpikes(_ s: SpikeTrap) {
        fixed("spikeplate", at: s.pos, height: 0.4)
        let e = place("spikes", at: s.pos, height: -45)
        let w = ModelEntity(mesh: .generatePlane(width: 1.2, depth: 1.2), materials: [UnlitMaterial(color: UIColor(hex: 0xff2a1a))])
        w.position = Ground.p(s.pos, 2)
        w.components.set(OpacityComponent(opacity: 0))
        roomRoot.addChild(w)
        spikeSet.append((s, e, w, -45))
    }

    /// side 0 = back-left wall (max y), 1 = back-right wall (max x).
    func addWall(at mid: CGPoint, side: Int, variant: Int, hash: Int) {
        let yaw: CGFloat = side == 0 ? 0 : -.pi / 2
        // Same meaning as the 2D wall art: 1 banner, 2 furnace grate, 3 skull.
        fixed(variant == 2 ? "wall2" : (variant == 3 ? "wall3" : "wall\(hash % 2)"), at: mid, yaw: yaw)
        if variant == 1 { fixed("banner", at: mid, yaw: yaw) }
    }

    func addTorch(at p: CGPoint, side: Int) {
        fixed("sconce", at: p, yaw: side == 0 ? 0 : -.pi / 2)
        let out = side == 0 ? CGPoint(x: 0, y: -12) : CGPoint(x: -12, y: 0)
        addFlame(at: p + out, height: 101, size: 1)
    }

    func addFlame(at p: CGPoint, height: CGFloat, size: Float) {
        hearths.append((p, height, size))
        if let f = Living.flame {
            // An upright card turned to the camera, which never turns away. It burns by itself.
            let e = ModelEntity(mesh: Paint.upright, materials: [f])
            e.scale = SIMD3(0.52, 0.66, 1) * size
            e.orientation = simd_quatf(angle: -.pi / 4, axis: [0, 1, 0])
            e.position = Ground.p(p, height) + SIMD3(0, 0.27 * size, 0)
            e.components.set(DynamicLightShadowComponent(castsShadow: false))
            roomRoot.addChild(e)
            return
        }
        let e = place("flame", at: p, yaw: rnd(0, 6), height: height, scale: size)
        flames.append((e, Float(rnd(0, 6)), size))
    }

    func addPillar(at p: CGPoint) { fades.append((p, place("pillar", at: p), 1)) }

    func addUrn(_ u: Breakable) {
        urns.append((u, place("urn", at: u.position, yaw: rnd(0, 6), scale: 0.92)))
    }

    func addDoor(_ d: Door) {
        fixed("door", at: d.position)
        gates.append((d, place("bars", at: d.position), 0))
        for n in [d.frameSprite, d.bars, d.glow] { n.isHidden = true }
        overlay(d.up, height: 0, at: { [weak d] in d?.position ?? .zero }, alive: { [weak d] in d?.parent != nil }, label: true)
    }

    /// Lifts an upright 2D node (labels, icons, health bars) into the overlay, pinned to a ground point.
    func overlay(_ n: SKNode, height: CGFloat, at g: @escaping () -> CGPoint, alive: @escaping () -> Bool, label: Bool = false) {
        n.removeFromParent()
        n.zRotation = 0
        n.xScale = 1
        n.yScale = 1
        overlays.append((n, g, height, alive, label))
    }

    /// Mirrors a sprite lying flat in the ground plane, children included, every frame.
    func flat(_ s: SKSpriteNode, raise: CGFloat = 0) {
        let f = Flat(s, layer: flats.count % 40, raise: raise)
        roomRoot.addChild(f.entity)
        flats.append(f)
        for case let c as SKSpriteNode in s.children { flat(c) }
    }

    /// Fallback for things without a model yet: the sprite itself, standing upright in the 3D room.
    func board(_ s: SKSpriteNode, dim: CGFloat = 0.85, at g: @escaping () -> CGPoint, alive: @escaping () -> Bool) {
        let b = Board(s, dim: dim, at: g, alive: alive)
        actorRoot.addChild(b.entity)
        boards.append(b)
    }

    // MARK: Actors

    func addPlayer(_ p: Player, glow: UIColor?) {
        guard let a = Actor3D(Stage3D.knight(p.weapon), yaw: p.facing) else {
            board(p.body, at: { [weak p] in p?.position ?? .zero }, alive: { [weak p] in p?.parent != nil })
            return
        }
        a.isPlayer = true
        if let g = glow { a.ignite(g, mask: "glow_" + Stage3D.knight(p.weapon)) }
        actorRoot.addChild(a.entity)
        actors[ObjectIdentifier(p)] = a
    }

    func hold(_ e: Enemy, burnt: Float) { actors[ObjectIdentifier(e)]?.held = burnt }

    func addEnemy(_ e: Enemy) {
        for case let s as SKSpriteNode in e.children where s !== e.shadowNode { flat(s) }
        let look = Stage3D.look(e)
        overlay(e.hpBack, height: (max(e.bodyHeight, look.tall * e.spriteScale) + 12) * Ground.upright, at: { [weak self, weak e] in
            guard let e = e else { return .zero }
            return self?.actors[ObjectIdentifier(e)]?.shown ?? e.position
        }, alive: { [weak e] in e?.parent != nil })
        // Burning, chilled or enraged: a pool of light at the feet, which also marks bosses' second phase.
        let aura = SKSpriteNode(texture: Tex.glow(), size: CGSize(width: e.radius * 5, height: e.radius * 5))
        aura.colorBlendFactor = 1
        aura.blendMode = .add
        aura.alpha = 0
        aura.zPosition = -0.8
        e.addChild(aura)
        flat(aura)
        auras.append((e, aura))
        if let a = Actor3D(look.model, yaw: e.heading) {
            a.bulk = look.size
            a.size = look.size * Float(e.spriteScale)
            a.keepsGlow = e.isLarge
            e.restTint = 0
            e.sprite.colorBlendFactor = 0      // a sprite's resting tint would read as a hit flash
            if e.kind == .wisp || e.kind == .totem {
                a.ignite(e.deathColor, mask: "glow_" + look.model, hot: 0.16)
            }
            actorRoot.addChild(a.entity)
            actors[ObjectIdentifier(e)] = a
            a.owner = e
            a.arrive()
        } else {
            board(e.sprite, at: { [weak e] in e?.position ?? .zero }, alive: { [weak e] in e?.parent != nil })
        }
    }

    /// Model, scale and height in ground units for each foe. The boss sizes match their 50-unit bodies.
    private static func look(_ e: Enemy) -> (model: String, size: Float, tall: CGFloat) {
        let d = min(max(e.depth, 0), 2)
        let m = model(e.kind, d)
        switch e.kind {
        case .imp: return (m, 1, 70)
        case .archer: return (m, 1, 100)
        case .brute: return (m, 1.22, 118)
        case .wisp: return (m, 0.92, 92)
        case .priest: return (m, 1, 112)
        case .boss: return (m, [2.0, 1.8, 1.7][d], 220)
        case .hound: return (m, 1.05, 70)
        case .slagcaster: return (m, 1.05, 90)
        case .crawler: return (m, 1, 62)
        case .warden: return (m, 1.12, 112)
        case .stalker: return (m, 1, 102)
        case .gloomeye: return (m, 1, 86)
        case .totem: return (m, 1.15, 118)
        case .champion: return (m, [1.95, 1.5, 1.5][d], [130, 185, 140][d])
        }
    }

    static func model(_ k: EnemyKind, _ d: Int) -> String {
        switch k {
        case .imp: return "imp"
        case .archer: return "archer"
        case .brute: return "brute"
        case .wisp: return "wisp"
        case .priest: return "priest"
        case .boss: return bosses[d]
        case .hound: return "hound"
        case .slagcaster: return "slagcaster"
        case .crawler: return "crawler"
        case .warden: return "warden"
        case .stalker: return "stalker"
        case .gloomeye: return "gloomeye"
        case .totem: return "totem"
        case .champion: return ["ashmaw", "morrow", "nhal"][d]
        }
    }
    private var auras: [(e: Enemy, s: SKSpriteNode)] = []

    private func syncAuras(_ game: GameScene) {
        auras.removeAll { $0.e.parent == nil }
        for a in auras {
            let e = a.e
            let rage = (e as? Boss)?.phase2 == true
            guard e.alive, rage || e.statusGlow.alpha > 0 else {
                a.s.alpha = 0
                continue
            }
            let burning = e.burnTime > 0
            a.s.color = burning || e.chillTime > 0 ? e.statusGlow.color : UIColor(hex: 0xff1a10)
            a.s.alpha = 0.5 + 0.15 * CGFloat(sinf(clock * 7))
            if burning && chance(0.12) { game.burst(at: e.position, color: a.s.color, count: 1, speed: 50, size: 6, life: 0.6) }
        }
    }

    func afterimage(of p: Player, color: UIColor) {
        guard let a = actors[ObjectIdentifier(p)], ghosts.count < 4 else { return }
        let g = a.snapshot(color)
        actorRoot.addChild(g)
        ghosts.append((g, 0.2))
    }

    // MARK: Projection

    /// Where a raised ground point appears, in the scene's own coordinates (the camera node included).
    func project(_ g: CGPoint, _ h: CGFloat) -> CGPoint {
        let rel = Ground.p(g, h) - eye
        let z = max(0.5, simd_dot(rel, fwd))
        let k = dist / z / Ground.scale
        return camScene + CGPoint(x: CGFloat(simd_dot(rel, right) * k), y: CGFloat(simd_dot(rel, up) * k))
    }

    private func aim(_ game: GameScene) {
        // The scene camera already carries follow, look-ahead, clamping, shake and zoom punch.
        camScene = game.cam.position
        let s = camScene
        let sum = 2 * s.y / isoK, dif = s.x / isoK
        let g = CGPoint(x: (sum + dif) / 2, y: (sum - dif) / 2)
        let visible = Float(game.size.height * game.cam.yScale) * Ground.scale
        dist = visible / 2 / tanf(fov * .pi / 360)
        eye = Ground.p(g) - fwd * dist
        camera.look(at: eye + fwd, from: eye, upVector: [0, 1, 0], relativeTo: nil)
        let half = tanf(fov * .pi / 360), wide = half * Float(game.size.width / max(1, game.size.height))
        fx.params.eye = SIMD4(eye, clock.truncatingRemainder(dividingBy: 2000))
        fx.params.right = SIMD4(right, wide)
        fx.params.up = SIMD4(up, half)
        fx.params.fwd = SIMD4(fwd, 0)
        fx.centre = dist
        fx.near = camera.camera.near
    }

    /// Specks of every body's burning copy, drawn once behind the dark so their shaders are ready before the first death.
    private var rehearsal: [Entity] = []

    private func rehearse() {
        guard !rehearsal.isEmpty else { return }
        for e in rehearsal { e.position = eye + fwd * dist * 0.9 }
        if calmFrames >= 4 || CACurrentMediaTime() - resetAt > 8 {
            rehearsal.forEach { bury($0) }
            rehearsal = []
        }
    }

    private var vents: [CGPoint] = []

    /// A few embers rise from fires and pools near the knight.
    private func smoulder(_ game: GameScene, _ dt: Float) {
        guard let s = sparks else { return }
        let at = game.player?.position ?? .zero
        let c = UIColor(red: CGFloat(look.fire.x), green: CGFloat(look.fire.y), blue: CGFloat(look.fire.z), alpha: 1)
        for h in hearths where h.pos.distance(to: at) < 620 && chance(CGFloat(dt) * 1.6) {
            s.emit(.ember, at: h.pos, height: h.height + 14, color: c, count: 1, speed: 16, size: 4, life: 1.4)
        }
        if let v = vents.randomElement(), v.distance(to: at) < 620, chance(CGFloat(dt) * min(9, CGFloat(vents.count) * 0.7)) {
            s.emit(.ember, at: v + CGPoint(x: rnd(-28, 28), y: rnd(-28, 28)), height: 3, color: c, count: 1, speed: 20, size: 5, life: 1.8)
        }
    }

    // MARK: Per-frame mirror

    func sync(_ game: GameScene, _ dt: CGFloat) {
        let d = Float(dt)
        clock += d
        graves.removeAll { $0.until < drawn }
        measure(d)
        spent = []
        timed("room pieces") { joinChunks() }
        aim(game)
        rehearse()
        syncAuras(game)
        timed("characters") { syncActors(game, d) }
        syncLights(game)
        let flatsFrom = CACurrentMediaTime()
        for b in boards { b.update() }
        boards.removeAll { b in
            if !b.alive() { bury(b.entity); return true }
            return false
        }
        for f in flats { f.update(in: game.world) }
        flats.removeAll { f in
            if f.gone { bury(f.entity); return true }
            return false
        }
        spent.append(("ground effects", CACurrentMediaTime() - flatsFrom))
        overlays.removeAll { o in
            if !o.alive() { o.node.removeFromParent(); return true }
            if o.node.parent == nil { game.topLayer.addChild(o.node) }
            let g = o.ground()
            o.node.position = project(g, o.height)
            if o.label { game.tidy(o.node, far: g.distance(to: game.player?.position ?? g)) }
            return false
        }
        timed("shots") { syncShots(game) }
        smoulder(game, d)
        timed("particles") { sparks?.step(d, right: right, up: up, toEye: -fwd) }
        syncRoom(game, d)
    }

    /// What the last frame's mirroring took, part by part, so a stall can say where it came from.
    private var spent: [(String, Double)] = []
    private func timed(_ what: String, _ work: () -> Void) {
        let t = CACurrentMediaTime()
        work()
        spent.append((what, CACurrentMediaTime() - t))
    }

    /// Live frame rate and memory, for judging the preview on a real phone.
    private func measure(_ dt: Float) {
        let now = CACurrentMediaTime()
        if lastFrame > 0 { worst = max(worst, now - lastFrame) }
        if RenderMode.showsStats, lastFrame > 0, now - lastFrame > 0.1 {
            let parts = spent.filter { $0.1 > 0.002 }.map { "\($0.0) \(Int($0.1 * 1000))" }.joined(separator: ", ")
            NSLog("CHECK hitch %d ms, %.1f s after the room was built, in our part: %@", Int((now - lastFrame) * 1000), now - builtAt, parts)
        }
        lastFrame = now
        frames += 1
        guard now - since >= 1 else { return }
        let mb = Stage3D.megabytes()
        stats.isHidden = !RenderMode.showsStats
        stats.text = "\(Int((Double(frames) / (now - since)).rounded())) fps   worst \(Int(worst * 1000)) ms   \(mb) MB   \(max(0, actors.count - 1)) foes   \(flats.count) marks   detail \(4 - step)/4"
        ease(Double(frames) / (now - since))
        since = now
        frames = 0
        worst = 0
    }

    /// How much there is of everything that comes and goes, to tell a leak from a cache.
    var census: String {
        func count(_ e: Entity) -> Int { e.children.reduce(1) { $0 + count($1) } }
        return "\(count(root)) entities, \(graves.count) kept, \(actors.count) actors, \(flats.count) flats, \(overlays.count) labels, \(Paint.weight) pictures"
    }

    /// What iOS counts against the game.
    static func megabytes() -> Int {
        var info = task_vm_info_data_t()
        var n = mach_msg_type_number_t(MemoryLayout<task_vm_info_data_t>.size / MemoryLayout<natural_t>.size)
        let ok = withUnsafeMutablePointer(to: &info) { p in
            p.withMemoryRebound(to: integer_t.self, capacity: Int(n)) { task_info(mach_task_self_, task_flavor_t(TASK_VM_INFO), $0, &n) }
        }
        return ok == KERN_SUCCESS ? Int(info.phys_footprint / 1_048_576) : 0
    }

    /// Phones that can't hold the frame rate get a slightly softer picture instead of a slower game.
    private func ease(_ fps: Double) {
        #if targetEnvironment(simulator)
        guard UserDefaults.standard.bool(forKey: "adapt") else { return }
        #endif
        // A second under 38 counts double: in the thick of a fight, waiting any longer would be worse than a softer picture.
        slow = fps < 38 ? slow + 2 : (fps < 52 ? slow + 1 : max(0, slow - 1))
        guard slow >= 4, step < 3 else { return }
        slow = 0
        step += 1
        if step >= 2 && !Look.low {
            Look.low = true
            dress()
        }
        view.contentScaleFactor = UIScreen.main.scale * [1, 0.8, 0.66, 0.55][step]
        print("ADAPT step \(step) at \(Int(fps)) fps")
    }
    private var slow = 0, step = 0
    let stats = UILabel()
    private var lastFrame = 0.0, since = 0.0, worst = 0.0, frames = 0

    private func syncActors(_ game: GameScene, _ dt: Float) {
        if let p = game.player, let a = actors[ObjectIdentifier(p)] {
            a.move(to: p.position, yaw: p.facing, sharp: p.isSwinging || p.dashTime > 0, dt)
            // The sprite blinks see-through while untouchable; a solid model pulses bright instead.
            a.show(alpha: Float(p.alpha), tint: p.body, pulse: p.body.alpha < 0.9)
            a.pose(p.anim, alias: p.clip3D, dying: p.dying ? 0.9 : nil, dt)
        }
        for (k, a) in actors {
            if a.isPlayer { continue }
            guard let e = a.owner, e.parent != nil else {
                bury(a.entity, a)
                actors[k] = nil
                continue
            }
            a.size = a.bulk * Float(e.spriteScale * e.up.xScale)
            a.lift = Float(min(0, e.up.position.y) + e.sprite.position.y * Ground.upright) * Ground.scale
            a.move(to: e.position, yaw: e.heading, sharp: false, dt)
            // Bodies stay solid for most of the 2D fade, so you never see through to their insides for long.
            a.fade(e.alive ? nil : (e.isLarge ? 1.95 : 0.95), dt)
            a.show(alpha: e.alive ? Float(e.alpha) : min(1, Float(e.alpha) * 2.5), tint: e.sprite, pulse: e.sprite.alpha < 0.9, plain: !e.alive,
                   status: e.burnTime > 0 || e.chillTime > 0 ? e.statusGlow.color : nil)
            a.pose(e.animator, alias: nil, dying: e.alive ? nil : (e.isLarge ? 1.2 : 0.55), dt)
        }
        ghosts = ghosts.compactMap { g in
            let t = g.t - dt
            if t <= 0 { bury(g.e); return nil }
            g.e.components.set(OpacityComponent(opacity: t / 0.2 * 0.35))
            return (g.e, t)
        }
    }

    /// Hands the six real lights to whichever 2D lights matter most on screen, fading at the cut-off so none pop.
    private func syncLights(_ game: GameScene) {
        let c = game.player?.position ?? .zero
        var found: [(l: GroundLight, s: CGFloat)] = []
        for case let l as GroundLight in game.lightLayer.children where l !== game.playerLight {
            let far = l.ground.distance(to: c)
            let s = l.radius / 300 / (1 + pow(far / 330, 2))
            if l.alpha > 0.02 && s > 0.02 { found.append((l, s)) }
        }
        found.sort { $0.s > $1.s }
        let most = Look.poolLights
        let cut = found.count > most && most > 0 ? found[most].s : 0
        for (i, p) in pool.enumerated() {
            if i == 0 {
                p.light.color = look.lamp
                p.light.attenuationRadius = 7
                p.light.intensity = Look.on("lamp") ? look.lampPower : 0
                p.position = Ground.p(c + CGPoint(x: -55, y: -55), 150)
                continue
            }
            guard i - 1 < min(most, found.count) else {
                p.light.intensity = 0
                continue
            }
            let f = found[i - 1]
            let fade = cut > 0 ? clamp((f.s - cut) / (cut * 0.3), 0, 1) : 1
            // Full-strength green or violet light would dye the whole room and everyone in it.
            p.light.color = Paint.mix(f.l.color, UIColor(hex: 0xfff0dc), look.torchWhite)
            p.light.attenuationRadius = max(1.5, Float(f.l.radius) * Ground.scale * 1.7)
            var glow = f.l.alpha
            if f.l.wavers {
                f.l.steady = f.l.steady < 0 ? glow : f.l.steady + (glow - f.l.steady) * 0.07
                glow = f.l.steady
            }
            p.light.intensity = Float(glow * fade) * 190000 * look.torchPower * powf(Float(f.l.radius) / 340, 1.6)
            p.position = Ground.p(f.l.ground, max(26, f.l.height * Ground.upright)) + f.l.push
        }
    }

    private func syncShots(_ game: GameScene) {
        for pr in game.projectiles where shots[ObjectIdentifier(pr)] == nil {
            let e = Entity()
            if pr.light?.radius ?? 0 > 100 {
                let r = Float(pr.radius) * Ground.scale
                // A hot heart in a strongly coloured shell; the shell is the size that hurts.
                for (size, white, alpha) in [(0.5, 0.7, 1), (1, 0, 0.75), (1.6, 0, 0.25)] as [(Float, CGFloat, Float)] {
                    let m = ModelEntity(mesh: Paint.sphere, materials: [Paint.glow(pr.tint, white)])
                    m.scale = SIMD3(repeating: size)
                    Stage3D.unshadowed(m)
                    if alpha < 1 { m.components.set(OpacityComponent(opacity: alpha)) }
                    e.addChild(m)
                }
                e.scale = SIMD3(repeating: r)
            } else {
                e.addChild(Kit.piece(pr.art.texture === Tex.pike() ? "pike" : "arrow"))
                // A streak behind it, so a thin shaft still reads at speed on a small screen.
                let len = Float(pr.art.size.width) * Ground.scale * 1.6
                let streak = ModelEntity(mesh: .generateBox(size: [len, 0.035, 0.035], cornerRadius: 0.015), materials: [Paint.glow(pr.hostile ? UIColor(hex: 0xff5a3a) : pr.tint, 0.2)])
                streak.position.x = -len * 0.75
                Stage3D.unshadowed(streak)
                streak.components.set(OpacityComponent(opacity: 0.45))
                e.addChild(streak)
            }
            actorRoot.addChild(e)
            shots[ObjectIdentifier(pr)] = (pr, e)
        }
        for (k, s) in shots {
            if s.node.dead || s.node.parent == nil {
                bury(s.e)
                shots[k] = nil
                continue
            }
            s.e.position = Ground.p(s.node.position, s.node.height * Ground.upright)
            s.e.orientation = Ground.yaw(s.node.vel.angle)
        }
    }

    private func syncRoom(_ game: GameScene, _ dt: Float) {
        for f in flames {
            let a = clock * 9 + f.phase
            f.e.scale = SIMD3(1 + 0.10 * sinf(a * 1.7), 1 + 0.20 * sinf(a) + 0.10 * sinf(a * 2.3), 1 + 0.10 * cosf(a * 1.3)) * f.size
            f.e.orientation = simd_quatf(angle: a * 0.25, axis: [0, 1, 0])
        }
        for i in gates.indices {
            let to: Float = gates[i].door.isOpen ? 2.9 : 0
            gates[i].lift += (to - gates[i].lift) * (1 - expf(-dt * 5))
            gates[i].bars.position.y = gates[i].lift
            gates[i].bars.isEnabled = gates[i].lift < 2.7
        }
        for i in spikeSet.indices {
            let s = spikeSet[i]
            let to: Float = s.trap.spikes.isHidden ? -45 : 0
            spikeSet[i].h += (to - s.h) * (1 - expf(-dt * (to == 0 ? 45 : 10)))
            s.e.position.y = spikeSet[i].h * Ground.scale
            s.warn.components.set(OpacityComponent(opacity: Float(min(0.7, s.trap.plate.colorBlendFactor * 1.1))))
        }
        urns.removeAll { u in
            if u.node.broken {
                fixed("shards", at: u.node.position, yaw: rnd(0, 6))
                bury(u.e)
                return true
            }
            return false
        }
        // Anything tall between the camera and the player turns to glass.
        guard let p = game.player else { return }
        let sp = isoProject(p.position)
        for i in fades.indices {
            let q = fades[i].pos, sq = isoProject(q)
            let hides = q.x + q.y < p.position.x + p.position.y && abs(sq.x - sp.x) < 62 && sp.y - sq.y > 0 && sp.y - sq.y < 120
            let to: Float = hides ? 0.28 : 1
            let a = fades[i].a
            if abs(a - to) < 0.004 { continue }
            var n = a + (to - a) * (1 - expf(-dt * 12))
            if abs(n - to) < 0.01 { n = to }
            fades[i].a = n
            if n >= 1 { fades[i].e.components.remove(OpacityComponent.self) } else { fades[i].e.components.set(OpacityComponent(opacity: n)) }
        }
    }
}

private extension GroundLight {
    /// Wall torches sit on the wall line. Their light stands well inside the room, or it burns out the stones beside it
    /// and leaves the floor dark.
    var push: SIMD3<Float> { height >= 95 ? SIMD3(-1.15, 0.1, 1.15) : .zero }
}
