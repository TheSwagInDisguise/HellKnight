import RealityKit
import UIKit

/// Every particle in the room: embers, sparks, dust and smoke. They live in two meshes whose corners are rewritten each
/// frame, so a hundred of them cost two draws, make no materials in a fight, and are hidden properly behind walls and bodies.
final class Sparks {
    enum Kind { case spark, ember, dust, smoke }

    private struct Bit {
        var p = SIMD3<Float>.zero, v = SIMD3<Float>.zero
        var age: Float = 0, life: Float = 0, size: Float = 0
        var drag: Float = 0, fall: Float = 0, grow: Float = 0
        var row = 0, soft = false, streak = false
    }
    private struct Corner {
        var p: SIMD3<Float>
        var uv: SIMD2<Float>
    }

    private let most = 260
    private var bits: [Bit] = []
    private var mesh: [LowLevelMesh] = []
    private var shown = [0, 0]
    let root = Entity()

    // The colours are painted on one sheet: a row each, fading from left to right.
    private static let steps = 8
    private static let hues: [UIColor] = {
        var c: [UIColor] = [.white, UIColor(hex: 0xffe0a0), UIColor(hex: 0xffb050), UIColor(hex: 0xb0a090), UIColor(hex: 0x6a6048), UIColor(hex: 0x40383a), UIColor(hex: 0x8a8a98), UIColor(hex: 0xc4161d)]
        for i in 0..<12 { c.append(UIColor(hue: CGFloat(i) / 12, saturation: 0.9, brightness: 1, alpha: 1)) }
        for i in 0..<12 { c.append(UIColor(hue: CGFloat(i) / 12, saturation: 0.5, brightness: 1, alpha: 1)) }
        return c
    }()
    private static let rgb: [SIMD3<Float>] = hues.map(parts)
    private static var sheets: [TextureResource] = []

    private static func parts(_ c: UIColor) -> SIMD3<Float> {
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
        c.getRed(&r, green: &g, blue: &b, alpha: &a)
        return SIMD3(Float(r), Float(g), Float(b))
    }

    private static func row(_ c: UIColor) -> Int {
        let q = parts(c)
        var best = 0, near = Float.greatestFiniteMagnitude
        for (i, h) in rgb.enumerated() {
            let d = simd_length_squared(h - q)
            if d < near { near = d; best = i }
        }
        return best
    }

    /// Hard bright dots for the first mesh, soft puffs for the second.
    private static func sheet(soft: Bool) -> TextureResource? {
        let cell: CGFloat = 32, size = CGSize(width: cell * CGFloat(steps), height: cell * CGFloat(hues.count))
        let f = UIGraphicsImageRendererFormat()
        f.scale = 1
        let im = UIGraphicsImageRenderer(size: size, format: f).image { r in
            let space = CGColorSpaceCreateDeviceRGB()
            for (y, c) in hues.enumerated() {
                for x in 0..<steps {
                    let a = pow(1 - CGFloat(x) / CGFloat(steps), soft ? 1 : 0.6) * (soft ? 0.4 : 1)
                    let mid = CGPoint(x: (CGFloat(x) + 0.5) * cell, y: (CGFloat(y) + 0.5) * cell)
                    let heart = soft ? c : Paint.mix(c, .white, 0.55)
                    let cols = [heart.withAlphaComponent(a).cgColor, c.withAlphaComponent(a * (soft ? 0.5 : 0.55)).cgColor, c.withAlphaComponent(0).cgColor] as CFArray
                    guard let g = CGGradient(colorsSpace: space, colors: cols, locations: soft ? [0, 0.5, 1] : [0, 0.35, 1]) else { continue }
                    r.cgContext.drawRadialGradient(g, startCenter: mid, startRadius: 0, endCenter: mid, endRadius: cell * 0.46, options: [])
                }
            }
        }
        guard let g = im.cgImage else { return nil }
        return try? TextureResource(image: g, withName: nil, options: .init(semantic: .color))
    }

    init?() {
        guard Look.on("particles") else { return nil }
        if Sparks.sheets.isEmpty { Sparks.sheets = [Sparks.sheet(soft: false), Sparks.sheet(soft: true)].compactMap { $0 } }
        guard Sparks.sheets.count == 2 else { return nil }
        let room = BoundingBox(min: SIMD3(-40, -20, -40), max: SIMD3(40, 20, 40))
        do {
            // The game runs on the main thread; these meshes insist on being told so.
            try MainActor.assumeIsolated { try build(room) }
        } catch {
            NSLog("CHECK no particles: %@", "\(error)")
            return nil
        }
        bits.reserveCapacity(most * 2)
    }

    @MainActor private func build(_ room: BoundingBox) throws {
        for i in 0..<2 {
            var d = LowLevelMesh.Descriptor()
            d.vertexCapacity = most * 4
            d.indexCapacity = most * 6
            d.indexType = .uint32
            d.vertexAttributes = [.init(semantic: .position, format: .float3, offset: 0), .init(semantic: .uv0, format: .float2, offset: 16)]
            d.vertexLayouts = [.init(bufferIndex: 0, bufferStride: MemoryLayout<Corner>.stride)]
            let m = try LowLevelMesh(descriptor: d)
            m.withUnsafeMutableIndices { raw in
                let ix = raw.bindMemory(to: UInt32.self)
                for q in 0..<most {
                    for (k, o) in [0, 1, 2, 0, 2, 3].enumerated() { ix[q * 6 + k] = UInt32(q * 4 + o) }
                }
            }
            m.withUnsafeMutableBytes(bufferIndex: 0) { raw in
                for k in 0..<raw.count { raw[k] = 0 }
            }
            // All quads are always drawn; the unused ones have no size. The mesh itself never changes shape.
            m.parts.replaceAll([LowLevelMesh.Part(indexOffset: 0, indexCount: most * 6, topology: .triangle, materialIndex: 0, bounds: room)])
            var mat = Paint.sheet(Sparks.sheets[i], add: i == 0)
            mat.faceCulling = .none
            let e = ModelEntity(mesh: try MeshResource(from: m), materials: [mat])
            e.components.set(DynamicLightShadowComponent(castsShadow: false))
            root.addChild(e)
            mesh.append(m)
        }
    }

    /// `push` is a direction on the ground that the bits favour; zero sends them all round.
    func emit(_ kind: Kind, at g: CGPoint, height: CGFloat = 20, color: UIColor, count: Int, speed: CGFloat, size: CGFloat = 7, life: CGFloat = 0.4, push: CGPoint = .zero) {
        let soft = kind == .dust || kind == .smoke
        let row = Sparks.row(color)
        let n = Look.low ? (count + 1) / 2 : count
        for _ in 0..<n {
            if bits.count >= most * 2 { return }
            var b = Bit()
            let a = CGFloat.random(in: 0...(2 * .pi))
            let way = push == .zero ? CGPoint(angle: a, length: 1) : CGPoint(angle: push.angle + rnd(-0.75, 0.75), length: 1)
            let s = Float(speed * rnd(0.35, 1)) * Ground.scale
            b.p = Ground.p(g + CGPoint(x: rnd(-6, 6), y: rnd(-6, 6)), height * rnd(0.5, 1.4))
            b.v = SIMD3(Float(way.x) * s, 0, -Float(way.y) * s)
            b.life = Float(life * rnd(0.6, 1.3))
            b.size = Float(size * rnd(0.6, 1.2)) * Ground.scale
            b.row = row
            b.soft = soft
            switch kind {
            case .spark:
                b.v.y = s * Float(rnd(0.2, 0.9))
                b.drag = 3; b.fall = 9; b.streak = true
            case .ember:
                b.v.y = Float(rnd(0.5, 1.5))
                b.drag = 1.8; b.fall = -0.5
            case .dust:
                b.v.y = Float(rnd(0.1, 0.5))
                b.drag = 5; b.fall = 0; b.grow = 2.0
            case .smoke:
                b.v.y = Float(rnd(0.6, 1.3))
                b.drag = 2.5; b.fall = -0.4; b.grow = 1.8
            }
            bits.append(b)
        }
    }

    func step(_ dt: Float, right: SIMD3<Float>, up: SIMD3<Float>, toEye: SIMD3<Float>) {
        MainActor.assumeIsolated { move(dt, right: right, up: up, toEye: toEye) }
    }

    @MainActor private func move(_ dt: Float, right: SIMD3<Float>, up: SIMD3<Float>, toEye: SIMD3<Float>) {
        guard !bits.isEmpty || shown[0] > 0 || shown[1] > 0 else { return }
        for i in bits.indices {
            bits[i].age += dt
            bits[i].v *= expf(-bits[i].drag * dt)
            bits[i].v.y -= bits[i].fall * dt
            bits[i].p += bits[i].v * dt
            if bits[i].fall > 0 && bits[i].p.y < 0.04 {     // sparks skip once on the stone
                bits[i].p.y = 0.04
                bits[i].v.y = abs(bits[i].v.y) * 0.35
            }
        }
        bits.removeAll { $0.age >= $0.life }
        let du = 1 / Float(Sparks.steps), dv = 1 / Float(Sparks.hues.count)
        for layer in 0..<2 {
            let mine = bits.lazy.filter { $0.soft == (layer == 1) }.prefix(most)
            let was = shown[layer]
            var n = 0
            mesh[layer].withUnsafeMutableBytes(bufferIndex: 0) { raw in
                let v = raw.bindMemory(to: Corner.self)
                for b in mine {
                    let t = b.age / b.life
                    let s = b.size * (b.soft ? 1 + b.grow * t : 1 - 0.7 * t)
                    var x = right * s * 0.5, y = up * s * 0.5
                    if b.streak {       // drawn out along the way it flies
                        let flat = b.v - toEye * simd_dot(b.v, toEye)
                        let l = simd_length(flat)
                        if l > 0.6 {
                            let along = flat / l
                            x = along * s * 0.5 * min(3.2, 1 + l * 0.45)
                            y = simd_cross(toEye, along) * s * 0.32
                        }
                    }
                    // v runs up from the bottom of the picture.
                    let u0 = Float(min(Sparks.steps - 1, Int(t * Float(Sparks.steps)))) * du, v0 = 1 - Float(b.row + 1) * dv
                    let k = n * 4
                    v[k] = Corner(p: b.p - x - y, uv: SIMD2(u0, v0))
                    v[k + 1] = Corner(p: b.p + x - y, uv: SIMD2(u0 + du, v0))
                    v[k + 2] = Corner(p: b.p + x + y, uv: SIMD2(u0 + du, v0 + dv))
                    v[k + 3] = Corner(p: b.p - x + y, uv: SIMD2(u0, v0 + dv))
                    n += 1
                }
                if was > n { for k in (n * 4)..<(was * 4) { v[k] = Corner(p: .zero, uv: .zero) } }
            }
            shown[layer] = n
        }
    }

    func clear() { bits.removeAll(keepingCapacity: true) }
}
