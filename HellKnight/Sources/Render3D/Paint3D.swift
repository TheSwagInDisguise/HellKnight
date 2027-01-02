import RealityKit
import SpriteKit
import UIKit

/// Shared meshes, materials and sprite-to-3D helpers.
enum Paint {
    static let sphere = MeshResource.generateSphere(radius: 1)
    static let ground = MeshResource.generatePlane(width: 1, depth: 1)
    static let upright = MeshResource.generatePlane(width: 1, height: 1)
    private static var additive: UnlitMaterial.Program?
    private static var textures: [ObjectIdentifier: (SKTexture, TextureResource)] = [:]
    private static var ambients: [Int: EnvironmentResource] = [:]

    /// `then` runs once the glowing blend mode is there for materials to use.
    static func prepare(_ then: @escaping () -> Void) {
        Task { @MainActor in
            var d = UnlitMaterial.Program.Descriptor()
            d.blendMode = .add
            additive = await UnlitMaterial.Program(descriptor: d)
            then()
        }
    }

    private static var glows: [String: TextureResource] = [:]

    /// A grey glow mask burned into one colour. A material's emissive colour is added to its map, not multiplied
    /// into it, so tinting there would light the whole body.
    static func glow(_ mask: String, _ c: UIColor, hot: CGFloat = 0) -> TextureResource? {
        let key = "\(mask) \(c)"
        if let k = glows[key] { return k }
        let t = SKTexture(imageNamed: mask)
        let full = CGRect(x: 0, y: 0, width: 1024, height: 1024)
        let f = UIGraphicsImageRendererFormat()
        f.scale = 1
        f.opaque = true
        let im = UIGraphicsImageRenderer(size: full.size, format: f).image { r in
            UIImage(cgImage: t.cgImage()).draw(in: full)
            c.setFill()
            r.fill(full, blendMode: .multiply)
            if hot > 0 { UIImage(cgImage: t.cgImage()).draw(in: full, blendMode: .plusLighter, alpha: hot) }
        }
        guard let g = im.cgImage, let made = try? TextureResource(image: g, withName: nil, options: .init(semantic: .color)) else { return nil }
        if glows.count > 7 { glows = [:] }
        glows[key] = made
        return made
    }

    static func texture(_ t: SKTexture) -> TextureResource? {
        let k = ObjectIdentifier(t)
        if let r = textures[k] { return r.1 }
        guard let r = try? TextureResource(image: t.cgImage(), withName: nil, options: .init(semantic: .color)) else { return nil }
        textures[k] = (t, r)
        return r
    }

    /// The 3D copies of drawn pictures go with them, once the drawing thread is done.
    static func forget() {
        for t in textures.values { Stage3D.shared?.keep(t.1) }
        textures = [:]
    }
    static var weight: Int { textures.count }

    /// Uploads pictures while the screen is still dark. The first use of each would otherwise stall a fight.
    static func warm(_ all: [SKTexture]) { for t in all { _ = texture(t) } }

    /// Unlit colour; `white` mixes toward a hot white core.
    static func glow(_ c: UIColor, _ white: CGFloat) -> UnlitMaterial {
        UnlitMaterial(color: mix(c, .white, white))
    }

    static func mix(_ a: UIColor, _ b: UIColor, _ t: CGFloat) -> UIColor {
        var r0: CGFloat = 0, g0: CGFloat = 0, b0: CGFloat = 0, a0: CGFloat = 0
        var r1: CGFloat = 0, g1: CGFloat = 0, b1: CGFloat = 0, a1: CGFloat = 0
        a.getRed(&r0, green: &g0, blue: &b0, alpha: &a0)
        b.getRed(&r1, green: &g1, blue: &b1, alpha: &a1)
        return UIColor(red: r0 + (r1 - r0) * t, green: g0 + (g1 - g0) * t, blue: b0 + (b1 - b0) * t, alpha: 1)
    }

    static func material(texture: SKTexture?, tint: UIColor, add: Bool) -> UnlitMaterial {
        var m: UnlitMaterial
        if add, let p = additive { m = UnlitMaterial(program: p) } else { m = UnlitMaterial() }
        if let t = texture, let r = Paint.texture(t) {
            m.color = .init(tint: tint, texture: .init(r))
            m.blending = .transparent(opacity: .init(scale: 1, texture: .init(r)))
        } else {
            m.color = .init(tint: tint)
            m.blending = .transparent(opacity: .init(scale: 1))
        }
        return m
    }

    /// For the particle meshes: one sheet of colours, glowing or see-through.
    static func sheet(_ r: TextureResource, add: Bool) -> UnlitMaterial {
        var m: UnlitMaterial
        if add, let p = additive { m = UnlitMaterial(program: p) } else { m = UnlitMaterial() }
        m.color = .init(tint: .white, texture: .init(r))
        m.blending = .transparent(opacity: .init(scale: 1, texture: .init(r)))
        m.writesDepth = false
        return m
    }

    /// A tiny painted sky for image-based light: dim and cool above, warm glow near the horizon.
    static func ambient(_ depth: Int) -> EnvironmentResource? {
        if let r = ambients[depth] { return r }
        let look = Look.of(depth), sky = UIColor(hex: look.sky), rim = UIColor(hex: look.horizon)
        let size = CGSize(width: 256, height: 128)
        let f = UIGraphicsImageRendererFormat()
        f.scale = 1
        f.opaque = true
        let img = UIGraphicsImageRenderer(size: size, format: f).image { c in
            let cols = [sky.cgColor, sky.scaled(0.7).cgColor, rim.scaled(0.6).cgColor, UIColor(hex: 0x080605).cgColor]
            let g = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: cols as CFArray, locations: [0, 0.35, 0.52, 0.62])!
            c.cgContext.drawLinearGradient(g, start: .zero, end: CGPoint(x: 0, y: size.height), options: [.drawsAfterEndLocation])
            // Small bright windows: metal picks them out as sharp glints, while rough bone and cloth only blur them away.
            for (x, y, w, a) in [(40.0, 26.0, 20.0, 0.9), (150, 18, 26, 0.8), (215, 38, 14, 1), (96, 44, 10, 0.8)] {
                c.cgContext.setFillColor(UIColor(hex: look.window).withAlphaComponent(a).cgColor)
                c.cgContext.fillEllipse(in: CGRect(x: x, y: y, width: w, height: w * 0.45))
            }
        }
        guard let cg = img.cgImage, let r = try? EnvironmentResource(equirectangular: cg, withName: "ambient\(depth)") else { return nil }
        ambients[depth] = r
        return r
    }
}

/// A flat ground sprite (slash, telegraph, sigil, splatter) mirrored as a 3D quad.
final class Flat {
    let entity = Entity()
    /// Replaced whole when the look changes, so nothing being drawn has its material swapped.
    private var quad: ModelEntity?
    private weak var node: SKSpriteNode?
    private var key = ""
    private var shownAlpha: CGFloat = -1
    private let lift: CGFloat
    private(set) var gone = false

    init(_ s: SKSpriteNode, layer: Int, raise: CGFloat = 0) {
        node = s
        lift = raise + 1.6 + CGFloat(layer) * 0.05
    }

    func update(in world: SKNode) {
        guard let n = node, n.parent != nil else {
            gone = true
            return
        }
        var alpha: CGFloat = 1, rot: CGFloat = 0, sx: CGFloat = 1, sy: CGFloat = 1, hidden = false
        var c: SKNode? = n
        while let x = c, x !== world {
            alpha *= x.alpha; rot += x.zRotation; sx *= x.xScale; sy *= x.yScale; hidden = hidden || x.isHidden
            c = x.parent
        }
        if c == nil {
            gone = true
            return
        }
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 1
        if n.texture == nil {
            n.color.getRed(&r, green: &g, blue: &b, alpha: &a)
            alpha *= a
        }
        entity.isEnabled = !hidden && alpha > 0.01
        guard entity.isEnabled else { return }
        let k = "\(n.texture.map { ObjectIdentifier($0).hashValue } ?? 0)|\(n.color.hash)|\(Int(n.colorBlendFactor * 20))"
        if k != key {
            key = k
            var tint = n.texture == nil ? n.color.withAlphaComponent(1) : Paint.mix(.white, n.color, n.colorBlendFactor)
            // Stains and floor markings aren't lights: hold them down to the level of the lit stone.
            if n.texture != nil && n.blendMode != .add && n.zPosition < 1.5 { tint = Paint.mix(tint, .black, 0.55) }
            let q = ModelEntity(mesh: Paint.ground, materials: [Paint.material(texture: n.texture, tint: tint, add: n.blendMode == .add)])
            if let old = quad { Stage3D.shared?.bury(old) }
            Stage3D.unshadowed(q)
            entity.addChild(q)
            quad = q
        }
        let mid = CGPoint(x: (0.5 - n.anchorPoint.x) * n.size.width, y: (0.5 - n.anchorPoint.y) * n.size.height)
        // `size` already includes the node's own scale, so undo it before converting.
        let own = CGPoint(x: mid.x / (n.xScale == 0 ? 1 : n.xScale), y: mid.y / (n.yScale == 0 ? 1 : n.yScale))
        entity.position = Ground.p(world.convert(own, from: n), lift + max(0, n.zPosition) * 0.03)
        entity.orientation = Ground.yaw(rot)
        let pw = n.xScale == 0 ? 0 : sx / n.xScale, ph = n.yScale == 0 ? 0 : sy / n.yScale
        entity.scale = SIMD3(max(0.001, Float(abs(n.size.width * pw)) * Ground.scale), 1, max(0.001, Float(abs(n.size.height * ph)) * Ground.scale))
        let shows = min(1, alpha)
        if abs(shows - shownAlpha) > 0.004 {
            shownAlpha = shows
            entity.components.set(OpacityComponent(opacity: Float(shows)))
        }
    }
}

/// An upright sprite standing in the 3D room, for anything that has no model yet.
final class Board {
    let entity = Entity()
    private var quad: ModelEntity?
    let alive: () -> Bool
    private weak var node: SKSpriteNode?
    private let ground: () -> CGPoint
    private let dim: CGFloat
    private var key = ""

    init(_ s: SKSpriteNode, dim: CGFloat, at g: @escaping () -> CGPoint, alive: @escaping () -> Bool) {
        node = s
        ground = g
        self.alive = alive
        self.dim = dim
        entity.orientation = simd_quatf(angle: -.pi / 4, axis: [0, 1, 0])
    }

    func update() {
        guard let n = node, let t = n.texture else { return }
        let f = n.colorBlendFactor
        let k = "\(ObjectIdentifier(t).hashValue)|\(Int(f * 10))|\(n.color.hash)"
        if k != key {
            key = k
            var m = UnlitMaterial()
            if let r = Paint.texture(t) {
                m.color = .init(tint: Paint.mix(UIColor(white: dim, alpha: 1), n.color, f), texture: .init(r))
                m.blending = .transparent(opacity: .init(scale: 1, texture: .init(r)))
                m.opacityThreshold = 0.35
            }
            let q = ModelEntity(mesh: Paint.upright, materials: [m])
            if let old = quad { Stage3D.shared?.bury(old) }
            Stage3D.unshadowed(q)
            entity.addChild(q)
            quad = q
        }
        let w = abs(n.size.width), h = abs(n.size.height)
        let flip: Float = n.xScale < 0 ? -1 : 1
        entity.scale = SIMD3(Float(w) * Ground.scale * flip, Float(h * Ground.upright) * Ground.scale, 1)
        entity.position = Ground.p(ground(), ((0.5 - n.anchorPoint.y) * h + n.position.y) * Ground.upright)
        var a = n.alpha
        var c = n.parent
        while let x = c { a *= x is SKScene ? 1 : x.alpha; c = x.parent }
        if a < 0.99 { entity.components.set(OpacityComponent(opacity: Float(a))) } else { entity.components.remove(OpacityComponent.self) }
    }
}

/// Room pieces exported by tools/assetgen, cloned so they share meshes and textures.
enum Kit {
    private static var pieces: [String: Entity] = [:]

    private static var realm = -1

    /// Each depth has its own set of pieces; only the current one stays in memory.
    static func load(_ depth: Int) {
        let d = min(max(depth, 0), 2)
        guard d != realm else { return }
        realm = d
        for p in pieces.values { Stage3D.shared?.keep(p) }
        pieces = [:]
        let set = ["cinder", "ossuary", "abyss"][d]
        for file in [set + "_kit", set + "_props", "scenery"] {
            guard let e = try? Entity.load(named: file) else {
                print("KIT missing \(file)")
                continue
            }
            if file == "scenery" { tint(e, Look.of(d).ruins) }
            collect(e)
        }
    }

    private static func tint(_ e: Entity, _ c: UIColor) {
        if let m = e as? ModelEntity, var comp = m.model {
            comp.materials = comp.materials.map { b in
                guard var p = b as? PhysicallyBasedMaterial else { return b }
                p.baseColor.tint = c
                return p
            }
            m.model = comp
        }
        for c2 in e.children { tint(c2, c) }
    }

    private static func collect(_ e: Entity) {
        if e.name.hasPrefix("p_"), pieces[String(e.name.dropFirst(2))] == nil {
            // The file's Z-up to Y-up turn sits on a parent, so bake it in before taking the piece on its own.
            let whole = Transform(matrix: e.transformMatrix(relativeTo: nil))
            let c = e.clone(recursive: true)
            c.transform = whole
            brighten(c)
            pieces[String(e.name.dropFirst(2))] = c
            return
        }
        for c in Array(e.children) { collect(c) }
    }

    /// USD can't carry an emissive strength, so molten parts get theirs here.
    private static func brighten(_ e: Entity) {
        if let m = e as? ModelEntity, var comp = m.model {
            comp.materials = comp.materials.map { b in
                guard var p = b as? PhysicallyBasedMaterial else { return b }
                p.emissiveIntensity = 1.35
                return p
            }
            m.model = comp
        }
        for c in e.children { brighten(c) }
    }

    /// Joins many placed pieces into one mesh, so a chunk of room costs one draw instead of dozens.
    static func merged(_ items: [(piece: String, at: float4x4)]) -> ModelEntity? {
        var pos: [SIMD3<Float>] = [], nor: [SIMD3<Float>] = [], uv: [SIMD2<Float>] = [], idx: [UInt32] = []
        var tan: [SIMD3<Float>] = [], bit: [SIMD3<Float>] = []
        var mats: [any RealityKit.Material] = []
        for it in items {
            guard let p = pieces[it.piece] else { continue }
            for (m, local) in models(p, p.transform.matrix) {
                guard let comp = m.model else { continue }
                if mats.isEmpty { mats = comp.materials }
                let contents = comp.mesh.contents
                for inst in contents.instances {
                    guard let model = contents.models[inst.model] else { continue }
                    let x = it.at * local * inst.transform
                    let r = float3x3(SIMD3(x.columns.0.x, x.columns.0.y, x.columns.0.z), SIMD3(x.columns.1.x, x.columns.1.y, x.columns.1.z), SIMD3(x.columns.2.x, x.columns.2.y, x.columns.2.z))
                    for part in model.parts {
                        guard let n = part.normals?.elements, let t = part.textureCoordinates?.elements, let ix = part.triangleIndices?.elements else { continue }
                        let base = UInt32(pos.count), ps = part.positions.elements
                        guard n.count == ps.count, t.count == ps.count else { continue }
                        for v in ps { let w = x * SIMD4(v, 1); pos.append(SIMD3(w.x, w.y, w.z)) }
                        for v in n { nor.append(simd_normalize(r * v)) }
                        uv.append(contentsOf: t)
                        if let a = part.tangents?.elements, let b = part.bitangents?.elements, a.count == ps.count, b.count == ps.count {
                            for v in a { tan.append(r * v) }
                            for v in b { bit.append(r * v) }
                        }
                        for i in ix { idx.append(base + i) }
                    }
                }
            }
        }
        guard !pos.isEmpty else { return nil }
        var part = MeshResource.Part(id: "part", materialIndex: 0)
        part.positions = MeshBuffers.Positions(pos)
        part.normals = MeshBuffers.Normals(nor)
        part.textureCoordinates = MeshBuffers.TextureCoordinates(uv)
        if tan.count == pos.count {
            part.tangents = MeshBuffers.Tangents(tan)
            part.bitangents = MeshBuffers.Tangents(bit)
        }
        part.triangleIndices = MeshBuffers.TriangleIndices(idx)
        var c = MeshResource.Contents()
        c.models = MeshModelCollection([MeshResource.Model(id: "room", parts: [part])])
        c.instances = MeshInstanceCollection([MeshResource.Instance(id: "room", model: "room")])
        guard let mesh = try? MeshResource.generate(from: c) else { return nil }
        return ModelEntity(mesh: mesh, materials: mats)
    }

    private static func models(_ e: Entity, _ at: float4x4) -> [(ModelEntity, float4x4)] {
        var out: [(ModelEntity, float4x4)] = []
        if let m = e as? ModelEntity, m.model != nil { out.append((m, at)) }
        for c in e.children { out += models(c, at * c.transform.matrix) }
        return out
    }

    static func piece(_ n: String) -> Entity {
        let holder = Entity()
        if let p = pieces[n] {
            holder.addChild(p.clone(recursive: true))
        } else {
            holder.addChild(ModelEntity(mesh: .generateBox(size: 0.5), materials: [UnlitMaterial(color: .magenta)]))
        }
        return holder
    }
}
