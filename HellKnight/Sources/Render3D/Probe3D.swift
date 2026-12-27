import RealityKit
import SpriteKit
import UIKit

/// `-shot probe3d`: a minimal scene using every RealityKit feature the 3D renderer depends on,
/// so CI can tell us what the simulator really draws.
final class Probe3DController: UIViewController {
    private let fx = PostFX()
    private var ar: ARView!
    private var rig: ModelEntity?
    private var link: CADisplayLink?
    private var t: Float = 0
    private var loaded: [String] = []
    private let label = SKLabelNode(fontNamed: "Menlo")

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black
        ar = ARView(frame: view.bounds, cameraMode: .nonAR, automaticallyConfigureSession: false)
        ar.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        ar.environment.background = .color(UIColor(hex: 0x120a08))
        fx.install(on: ar)
        view.addSubview(ar)

        let sk = SKView(frame: view.bounds)
        sk.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        sk.allowsTransparency = true
        sk.backgroundColor = .clear
        view.addSubview(sk)
        let scene = SKScene(size: view.bounds.size)
        scene.scaleMode = .resizeFill
        scene.backgroundColor = .clear
        label.fontSize = 12
        label.horizontalAlignmentMode = .left
        label.verticalAlignmentMode = .bottom
        label.numberOfLines = 0
        label.position = CGPoint(x: 70, y: 20)
        scene.addChild(label)
        sk.presentScene(scene)

        build()
        link = CADisplayLink(target: self, selector: #selector(tick))
        link?.add(to: .main, forMode: .common)
    }

    private func build() {
        let root = AnchorEntity(world: .zero)
        ar.scene.addAnchor(root)

        func box(_ s: SIMD3<Float>, _ p: SIMD3<Float>, _ c: UIColor, _ r: Float, _ m: Bool = false) {
            let mat = SimpleMaterial(color: c, roughness: .float(r), isMetallic: m)
            let e = ModelEntity(mesh: .generateBox(size: s, cornerRadius: 0.03), materials: [mat])
            e.position = p
            root.addChild(e)
        }
        box([14, 0.2, 14], [0, -0.45, 0], UIColor(white: 0.12, alpha: 1), 0.8)
        box([0.8, 0.8, 0.8], [-1.9, 0.4, 1.9], UIColor(white: 0.8, alpha: 1), 0.25, true)

        // Real baked assets from tools/assetgen.
        for (name, p, yaw) in [("probe_kit", SIMD3<Float>(0, 0, 0), Float(0)), ("knight", [-0.4, 0, 0.2], -0.5), ("imp", [1.0, 0, 1.5], 2.4)] {
            do {
                let e = try Entity.load(named: name)
                let holder = Entity()
                holder.addChild(e)
                holder.position = p
                holder.orientation = simd_quatf(angle: yaw, axis: [0, 1, 0])
                root.addChild(holder)
                loaded.append("\(name):\(firstSkinned(e)?.jointNames.count ?? 0)")
            } catch {
                loaded.append("\(name):FAILED")
                print("PROBE \(name) failed: \(error)")
            }
        }

        // Emissive cube: should bloom.
        var glow = PhysicallyBasedMaterial()
        glow.baseColor = .init(tint: .black)
        glow.emissiveColor = .init(color: UIColor(hex: 0xff6a1f))
        glow.emissiveIntensity = 3
        let ember = ModelEntity(mesh: .generateSphere(radius: 0.35), materials: [glow])
        ember.position = [0.2, 0.35, 2.2]
        root.addChild(ember)

        // Skinned USDZ, bent from code every frame.
        do {
            let e = try Entity.load(named: "probe_rig")
            e.position = [2.2, 0, 1.4]
            e.scale = [0.6, 0.6, 0.6]
            root.addChild(e)
            rig = firstSkinned(e)
        } catch {
            print("PROBE load failed: \(error)")
        }

        let sun = DirectionalLight()
        sun.light.intensity = 2500
        sun.light.color = UIColor(hex: 0xc8d4ff)
        sun.shadow = DirectionalLightComponent.Shadow(maximumDistance: 30, depthBias: 2)
        sun.look(at: .zero, from: [3, 7, 4], relativeTo: nil)
        root.addChild(sun)
        for (i, c) in [0xff6a1f, 0x9dff6e, 0x9a7cff].enumerated() {
            let l = PointLight()
            l.light.color = UIColor(hex: UInt32(c))
            l.light.intensity = 60000
            l.light.attenuationRadius = 5
            l.position = [Float(i - 1) * 3, 1.2, 1.8]
            root.addChild(l)
        }

        var p = ParticleEmitterComponent()
        p.emitterShape = .plane
        p.emitterShapeSize = [8, 0.1, 8]
        p.speed = 0.5
        p.mainEmitter.birthRate = 60
        p.mainEmitter.size = 0.06
        p.mainEmitter.lifeSpan = 3
        p.mainEmitter.color = .constant(.single(UIColor(hex: 0xff8a3a)))
        p.mainEmitter.blendMode = .additive
        let em = Entity()
        em.components.set(p)
        root.addChild(em)

        let cam = PerspectiveCamera()
        cam.camera.fieldOfViewInDegrees = 25
        let d: Float = 18, el: Float = .pi / 6
        cam.look(at: [0, 0.8, 0], from: [-d * cos(el) * 0.7071, 0.8 + d * sin(el), d * cos(el) * 0.7071], relativeTo: nil)
        root.addChild(cam)
    }

    private func firstSkinned(_ e: Entity) -> ModelEntity? {
        if let m = e as? ModelEntity, !m.jointNames.isEmpty { return m }
        for c in e.children { if let m = firstSkinned(c) { return m } }
        return nil
    }

    @objc private func tick() {
        t += 1.0 / 60
        if let r = rig, r.jointTransforms.count > 1 {
            r.jointTransforms[1].rotation = simd_quatf(angle: 0.9, axis: [0, 0, 1])
        }
        let top = ar.project([0, 2, 0]).map { "\(Int($0.x)),\(Int($0.y))" } ?? "nil"
        label.text = "assets: \(loaded.joined(separator: "  "))\npost: \(fx.note)  frames: \(fx.frames)\nrig joints: \(rig?.jointNames.joined(separator: " ") ?? "NONE")\nproject: \(top)  gpu: \(MTLCreateSystemDefaultDevice()?.name ?? "none")"
    }
}
