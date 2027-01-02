import Metal
import RealityKit
import UIKit

/// Materials that move by themselves: lava, flames and burning bodies. All are made while a room loads and never changed
/// afterwards. Any of them can fail to build (Apple's simulator sometimes refuses), so each is optional and whoever asks
/// has the older look to fall back on.
enum Living {
    private(set) static var lava: CustomMaterial?
    private(set) static var flame: CustomMaterial?
    private static let library = MTLCreateSystemDefaultDevice()?.makeDefaultLibrary()
    private static var realm = -1

    static func load(_ depth: Int) {
        guard depth != realm else { return }
        realm = depth
        for m in [lava, flame] { if let m = m { Stage3D.shared?.keep(Kept(m)) } }
        let look = Look.of(depth)
        lava = Look.on("lava") ? make("lava_surface", .lit, look.heat) : nil
        flame = Look.on("flames") ? make("flame_surface", .unlit, look.fire) : nil
        flame?.blending = .transparent(opacity: .init(floatLiteral: 1))
        flame?.faceCulling = .none
        flame?.writesDepth = false
    }

    private static func make(_ shader: String, _ model: CustomMaterial.LightingModel, _ value: SIMD4<Float>) -> CustomMaterial? {
        guard let lib = library else { return nil }
        do {
            var m = try CustomMaterial(surfaceShader: .init(named: shader, in: lib), lightingModel: model)
            m.custom.value = value
            return m
        } catch {
            NSLog("CHECK no %@: %@", shader, "\(error)")
            return nil
        }
    }

    /// Built once and copied for every body. Building one per body and room was never given back by RealityKit: about
    /// 1 MB more with every room.
    private static let burning: CustomMaterial? = make("dissolve_surface", .lit, .zero)

    /// The body's own colours and glow, with a burning edge; nil if that can't be made.
    static func dissolving(_ mats: [any RealityKit.Material], edge: SIMD3<Float>) -> [any RealityKit.Material]? {
        guard Look.on("dissolve"), let mold = burning else { return nil }
        var out: [any RealityKit.Material] = []
        for b in mats {
            guard let p = b as? PhysicallyBasedMaterial, let skin = p.baseColor.texture, let glow = p.emissiveColor.texture else { return nil }
            var m = mold
            m.baseColor = .init(tint: .white, texture: .init(skin.resource))
            m.emissiveColor = .init(color: .white, texture: .init(glow.resource))
            m.custom.value = SIMD4(edge, 0)
            out.append(m)
        }
        return out
    }

    /// Lets a material, which is a value, wait its turn to be let go of.
    private final class Kept {
        let m: CustomMaterial
        init(_ m: CustomMaterial) { self.m = m }
    }
}
