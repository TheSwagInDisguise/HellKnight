import Metal
import MetalPerformanceShaders
import RealityKit

/// Bloom and colour grading for the 3D view, run as an ARView post-process callback.
final class PostFX {
    struct Params {
        var tint = SIMD4<Float>(1, 1, 1, 1.05)
        var threshold: Float = 0.72
        var bloom: Float = 0.75
        var vignette: Float = 0.28
        var contrast: Float = 0.22
    }

    var params = Params()
    private(set) var frames = 0
    private(set) var note = "not prepared"
    private var bright: MTLComputePipelineState?
    private var composite: MTLComputePipelineState?
    private var half: MTLTexture?
    private var blurred: MTLTexture?
    private var blur: MPSImageGaussianBlur?

    func install(on view: ARView) {
        view.renderCallbacks.prepareWithDevice = { [weak self] device in self?.prepare(device) }
        view.renderCallbacks.postProcess = { [weak self] ctx in self?.process(ctx) }
    }

    private func prepare(_ device: MTLDevice) {
        guard let lib = device.makeDefaultLibrary(),
              let b = lib.makeFunction(name: "post_bright"),
              let c = lib.makeFunction(name: "post_composite") else {
            note = "no metal library"
            return
        }
        do {
            bright = try device.makeComputePipelineState(function: b)
            composite = try device.makeComputePipelineState(function: c)
            blur = MPSImageGaussianBlur(device: device, sigma: 7)
            blur?.edgeMode = .clamp
            note = "ready"
        } catch {
            note = "pipeline: \(error)"
        }
    }

    /// GPUs older than Apple2 can't write to sRGB textures from compute, so they get a linear view.
    private func writable(_ ctx: ARView.PostProcessContext) -> MTLTexture {
        let t = ctx.targetColorTexture
        if ctx.device.supportsFamily(.apple2) { return t }
        return t.makeTextureView(pixelFormat: .bgra8Unorm) ?? t
    }

    private func passthrough(_ ctx: ARView.PostProcessContext) {
        let e = ctx.commandBuffer.makeBlitCommandEncoder()
        e?.copy(from: ctx.sourceColorTexture, to: ctx.targetColorTexture)
        e?.endEncoding()
    }

    private func process(_ ctx: ARView.PostProcessContext) {
        frames += 1
        let src = ctx.sourceColorTexture, dst = writable(ctx)
        guard let bright = bright, let composite = composite, let blur = blur else { return passthrough(ctx) }
        let w = max(1, src.width / 4), h = max(1, src.height / 4)
        if half == nil || half?.width != w || half?.height != h {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: w, height: h, mipmapped: false)
            d.usage = [.shaderRead, .shaderWrite]
            d.storageMode = .private
            half = ctx.device.makeTexture(descriptor: d)
            blurred = ctx.device.makeTexture(descriptor: d)
            note = "src \(src.pixelFormat.rawValue) dst \(dst.pixelFormat.rawValue) \(src.width)x\(src.height)"
        }
        guard let half = half, let blurred = blurred else { return passthrough(ctx) }
        var p = params
        if p.bloom > 0, let e = ctx.commandBuffer.makeComputeCommandEncoder() {
            e.setComputePipelineState(bright)
            e.setTexture(src, index: 0)
            e.setTexture(half, index: 1)
            e.setBytes(&p, length: MemoryLayout<Params>.stride, index: 0)
            dispatch(e, w, h, bright)
            e.endEncoding()
        }
        if p.bloom > 0 { blur.encode(commandBuffer: ctx.commandBuffer, sourceTexture: half, destinationTexture: blurred) }
        if let e = ctx.commandBuffer.makeComputeCommandEncoder() {
            e.setComputePipelineState(composite)
            e.setTexture(src, index: 0)
            e.setTexture(blurred, index: 1)
            e.setTexture(dst, index: 2)
            e.setBytes(&p, length: MemoryLayout<Params>.stride, index: 0)
            dispatch(e, dst.width, dst.height, composite)
            e.endEncoding()
        }
    }

    /// Whole threadgroups only: older GPUs (and the simulator) can't dispatch partial ones.
    private func dispatch(_ e: MTLComputeCommandEncoder, _ w: Int, _ h: Int, _ s: MTLComputePipelineState) {
        let tw = s.threadExecutionWidth, th = max(1, min(8, s.maxTotalThreadsPerThreadgroup / tw))
        e.dispatchThreadgroups(MTLSize(width: (w + tw - 1) / tw, height: (h + th - 1) / th, depth: 1),
                               threadsPerThreadgroup: MTLSize(width: tw, height: th, depth: 1))
    }
}
