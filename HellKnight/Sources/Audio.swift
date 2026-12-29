import AVFoundation
import QuartzCore
import UIKit

/// Sound effects. The files are made by tools/soundgen; common ones have several takes, picked at random.
enum Sfx: String, CaseIterable {
    case swing, swingPike, swingFist, hit, hitHeavy, enemyHurt, playerHurt, dash, cast, special, slam, death, explode
    case shoot, orbs, pickup, coin, heal, boon, door, roar, urn, spikes, portal, lightning, step, ui, clear, defeat, victory
    case block, growl, dig, charge, beam
}

func sfx(_ s: Sfx, _ volume: Float = 1) { Audio.shared.play(s, volume: volume) }

/// What the music should be doing. Realms have a calm layer and a fight layer that fades in over it.
enum Score: Equatable {
    case silence, sanctum, realm(Int), boss(Int)

    static func name(_ depth: Int) -> String { ["cinder", "ossuary", "abyss"][min(max(depth, 0), 2)] }
}

/// One endlessly looping file on its own player.
private final class Deck {
    /// The files carry this much extra loop on both ends, so cutting exactly one loop length out of the
    /// middle joins up cleanly whatever delay the AAC decoder adds.
    static let pad: AVAudioFramePosition = 8192
    let node = AVAudioPlayerNode()
    let url: URL
    let frames: AVAudioFrameCount
    var volume: Float = 0
    var target: Float = 0
    private var alive = true

    init(url: URL, frames: Int) {
        self.url = url
        self.frames = AVAudioFrameCount(frames)
    }

    /// Queues one more time round. Two are always queued, streamed from disk.
    func queue() {
        guard alive, let f = try? AVAudioFile(forReading: url) else { return }
        node.scheduleSegment(f, startingFrame: Deck.pad, frameCount: frames, at: nil, completionCallbackType: .dataConsumed) { [weak self] _ in
            DispatchQueue.main.async { self?.queue() }
        }
    }

    func stop() {
        alive = false
        node.stop()
    }
}

final class Audio {
    static let shared = Audio()

    private let engine = AVAudioEngine()
    private let effects = AVAudioMixerNode()
    private let music = AVAudioMixerNode()
    /// Catches the peaks when many loud sounds land together.
    private let limiter = AVAudioUnitEffect(audioComponentDescription: AudioComponentDescription(
        componentType: kAudioUnitType_Effect, componentSubType: kAudioUnitSubType_PeakLimiter,
        componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0))
    private var players: [AVAudioPlayerNode] = []
    private var buffers: [Sfx: [AVAudioPCMBuffer]] = [:]
    private var lastPlayed: [Sfx: CFTimeInterval] = [:]
    private var lastTake: [Sfx: Int] = [:]
    private var index = 0
    private var ready = false
    private var decks: [String: Deck] = [:]
    private var lengths: [String: Int] = [:]
    private var score = Score.silence
    private var timer: Timer?

    /// 0 calm, 1 fighting.
    private(set) var intensity: Float = 0
    /// Turned down behind the pause screen.
    var ducked = false { didSet { applyVolumes() } }

    func start() {
        guard !ready else { return }
        let session = AVAudioSession.sharedInstance()
        try? session.setCategory(.ambient, options: [.mixWithOthers])
        try? session.setActive(true)
        guard let mono = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 1),
              let stereo = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2) else { return }
        for n in [effects, music, limiter] as [AVAudioNode] { engine.attach(n) }
        let sum = AVAudioMixerNode()
        engine.attach(sum)
        engine.connect(effects, to: sum, format: stereo)
        engine.connect(music, to: sum, format: stereo)
        engine.connect(sum, to: limiter, format: stereo)
        engine.connect(limiter, to: engine.mainMixerNode, format: stereo)
        for _ in 0..<14 {
            let p = AVAudioPlayerNode()
            engine.attach(p)
            engine.connect(p, to: effects, format: mono)
            players.append(p)
        }
        for s in Sfx.allCases {
            var takes: [AVAudioPCMBuffer] = []
            while let u = Bundle.main.url(forResource: "\(s.rawValue)\(takes.count)", withExtension: "wav"),
                  let f = try? AVAudioFile(forReading: u),
                  let b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: AVAudioFrameCount(f.length)),
                  (try? f.read(into: b)) != nil {
                takes.append(b)
            }
            buffers[s] = takes
        }
        if let u = Bundle.main.url(forResource: "music", withExtension: "json"), let d = try? Data(contentsOf: u) {
            lengths = (try? JSONDecoder().decode([String: Int].self, from: d)) ?? [:]
        }
        ready = true
        applyVolumes()
        do { try engine.start() } catch { NSLog("AUDIO engine did not start: \(error)") }
        let c = NotificationCenter.default
        c.addObserver(self, selector: #selector(revive), name: .AVAudioEngineConfigurationChange, object: engine)
        c.addObserver(self, selector: #selector(revive), name: UIApplication.didBecomeActiveNotification, object: nil)
        c.addObserver(self, selector: #selector(revive), name: AVAudioSession.interruptionNotification, object: nil)
        c.addObserver(self, selector: #selector(othersChanged), name: AVAudioSession.silenceSecondaryAudioHintNotification, object: nil)
        if ShotMode.name != nil {
            let missing = Sfx.allCases.filter { (buffers[$0] ?? []).isEmpty }.map { $0.rawValue }
            NSLog("AUDIO effects \(buffers.values.reduce(0) { $0 + $1.count }) missing \(missing) running \(engine.isRunning)")
            for (n, l) in lengths {
                guard let u = Bundle.main.url(forResource: n, withExtension: "m4a"), let f = try? AVAudioFile(forReading: u) else {
                    NSLog("AUDIO track missing \(n)")
                    continue
                }
                if f.length < AVAudioFramePosition(l) + Deck.pad { NSLog("AUDIO track too short \(n) \(f.length)") }
            }
        }
    }

    // MARK: Volume

    /// Follows the sliders, the pause screen, and whether the player has their own music on.
    func applyVolumes() {
        effects.outputVolume = pow(Settings.effects, 1.6)
        let theirs = AVAudioSession.sharedInstance().secondaryAudioShouldBeSilencedHint
        music.outputVolume = theirs ? 0 : pow(Settings.music, 1.6) * (ducked ? 0.35 : 1)
    }

    @objc private func othersChanged() { DispatchQueue.main.async { self.applyVolumes() } }

    /// After a call, a headphone change or time in the background the engine may have stopped.
    @objc private func revive() {
        DispatchQueue.main.async {
            guard self.ready, UIApplication.shared.applicationState != .background else { return }
            self.applyVolumes()
            if self.engine.isRunning { return }
            try? AVAudioSession.sharedInstance().setActive(true)
            guard (try? self.engine.start()) != nil else { return }
            for (_, d) in self.decks { self.drop(d) }
            self.decks.removeAll()
            self.retune()
        }
    }

    // MARK: Effects

    func play(_ s: Sfx, volume: Float = 1) {
        guard ready, engine.isRunning, let takes = buffers[s], !takes.isEmpty, !players.isEmpty else { return }
        let now = CACurrentMediaTime()
        if let last = lastPlayed[s], now - last < 0.035 { return }
        lastPlayed[s] = now
        var i = Int.random(in: 0..<takes.count)
        if takes.count > 1, i == lastTake[s] { i = (i + 1) % takes.count }
        lastTake[s] = i
        let p = players[index]
        index = (index + 1) % players.count
        p.stop()
        p.volume = volume
        p.scheduleBuffer(takes[i], at: nil, options: [], completionHandler: nil)
        p.play()
    }

    // MARK: Music

    func play(_ s: Score) {
        guard s != score else { return }
        score = s
        if case .boss = s {} else { intensity = 0 }
        retune()
    }

    func set(intensity v: Float) {
        guard v != intensity else { return }
        intensity = v
        retune()
    }

    /// Works out which files should be sounding, starts the missing ones together and fades the rest.
    private func retune() {
        guard ready else { return }
        var want: [String: Float] = [:]
        switch score {
        case .silence: break
        case .sanctum: want["sanctum"] = 0.9
        case .realm(let d):
            want[Score.name(d) + "_calm"] = 0.85
            want[Score.name(d) + "_fight"] = intensity
            want["air\(min(max(d, 0), 2))"] = 0.8
        case .boss(let d): want["boss\(min(max(d, 0), 2))"] = 1
        }
        var fresh: [Deck] = []
        for (n, v) in want {
            if let d = decks[n] {
                d.target = v
            } else if engine.isRunning, let l = lengths[n], let u = Bundle.main.url(forResource: n, withExtension: "m4a"),
                      let stereo = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2) {
                let d = Deck(url: u, frames: l)
                d.target = v
                engine.attach(d.node)
                engine.connect(d.node, to: music, format: stereo)
                d.node.volume = 0
                d.queue()
                d.queue()
                decks[n] = d
                fresh.append(d)
            }
        }
        for (n, d) in decks where want[n] == nil { d.target = 0 }
        // The two layers of a realm must start on the same sample.
        let at = AVAudioTime(hostTime: mach_absolute_time() + AVAudioTime.hostTime(forSeconds: 0.12))
        for d in fresh { d.node.play(at: at) }
        if timer == nil {
            let t = Timer(timeInterval: 1 / 30, repeats: true) { [weak self] _ in self?.fade() }
            RunLoop.main.add(t, forMode: .common)
            timer = t
        }
    }

    private func fade() {
        var settled = true
        for (n, d) in decks {
            let step: Float = d.target > d.volume ? 0.03 : 0.016
            if abs(d.target - d.volume) <= step { d.volume = d.target } else {
                d.volume += d.target > d.volume ? step : -step
                settled = false
            }
            d.node.volume = d.volume
            if d.volume == 0, d.target == 0, !n.hasSuffix("_fight") || !decksInUse(n) {
                drop(d)
                decks[n] = nil
            }
        }
        if settled {
            timer?.invalidate()
            timer = nil
        }
    }

    /// A silent fight layer keeps running while its realm plays, so it is still in step when needed.
    private func decksInUse(_ name: String) -> Bool {
        if case .realm(let d) = score { return name.hasPrefix(Score.name(d)) }
        return false
    }

    private func drop(_ d: Deck) {
        d.stop()
        engine.detach(d.node)
    }
}
