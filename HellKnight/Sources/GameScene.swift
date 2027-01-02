import SpriteKit
import UIKit

enum GameState { case playing, choosing, transition, dead, victory, paused }

final class GameScene: BaseScene {
    let runData: RunState
    let isoRoot = SKNode()
    /// The realm whose drawn pictures are in memory.
    static var paintedRealm = -1
    /// Asked to pause while a room was loading; done as soon as it is there.
    var pauseOwed = false
    deinit { NSLog("CHECK a game scene was let go") }

    let world = SKNode()
    let topLayer = SKNode()
    let cam = SKCameraNode()
    let hud = HUD()
    let controls = Controls()
    var player: Player!
    var room: Room!
    var enemies: [Enemy] = []
    var pools: [FirePool] = []
    /// Seconds left in which the next strike must crit (Night Storm).
    var sureCrit: CGFloat = 0
    /// Foes already struck by this dash (Iron Spurs).
    var spurred = Set<ObjectIdentifier>()
    var wardSpent = false
    var projectiles: [Projectile] = []
    var pickups: [Pickup] = []
    var doors: [Door] = []
    var boss: Boss?
    var state: GameState = .playing
    var lastTime: TimeInterval = 0
    var hitstop: CGFloat = 0
    var task = Errand.none
    var holdLeft: CGFloat = 0, holdNext: CGFloat = 0
    /// Set when a task ends the fight, so foes still climbing out of their portals never arrive.
    var abortSpawns = false
    var roomHits = 0
    private(set) var veiled = false
    var strikes = 0
    var shakeAmt: CGFloat = 0
    var camBase = CGPoint.zero
    var waves: [[EnemyKind]] = []
    var pendingSpawns = 0
    var combatStarted = false
    var roomCleared = false
    var doorsOpen = false
    var overlay: SKNode?
    var runRecorded = false
    let lightLayer = SKEffectNode()
    let lightBase = SKSpriteNode(color: .white, size: CGSize(width: 10, height: 10))
    let fogLayer = SKNode()
    var playerLight: GroundLight?
    var camBaseScale: CGFloat = 1
    var zoomPunch: CGFloat = 0
    var shot: String?
    private let robot = Robot.on ? Robot() : nil
    var breakables: [Breakable] = []
    var spikes: [SpikeTrap] = []
    var spikeClock: CGFloat = 0
    var hazardTick: CGFloat = 0
    var flowTimer: CGFloat = 0
    var playerGhost: SKSpriteNode?
    var shakeTime: CGFloat = 0
    var shotTimer: CGFloat = 0
    var guide: Guide?

    init(size: CGSize, runData: RunState) {
        self.runData = runData
        super.init(size: size)
        scaleMode = .resizeFill
        anchorPoint = CGPoint(x: 0.5, y: 0.5)
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func didMove(to view: SKView) {
        backgroundColor = Palette.of(runData.depth).bg
        isoRoot.yScale = 0.5
        world.zRotation = .pi / 4
        isoRoot.addChild(world)
        addChild(isoRoot)
        topLayer.zPosition = 800
        addChild(topLayer)
        setupLighting()
        addChild(cam)
        camera = cam
        hud.zPosition = 1000
        cam.addChild(hud)
        hud.setup()
        Feats.announce = { [weak self] f in
            self?.hud.toast(f.title, f.desc + "  ·  +\(f.souls) Soul Shards" + (f.relic.map { "  ·  New relic: \($0.name)" } ?? ""), color: Ink.gold)
        }
        hud.onPause = { [weak self] in self?.showPause() }
        controls.zPosition = 10
        hud.addChild(controls)
        layoutUI()
        enter3D(view)
        buildRoom()
        if shot == nil {
            NotificationCenter.default.addObserver(self, selector: #selector(leftApp), name: UIApplication.willResignActiveNotification, object: nil)
        }
        reveal(0.6) {}
    }

    /// Lifts the darkness once the new chamber is really on screen; nothing in it moves before that.
    func reveal(_ duration: CGFloat, _ done: @escaping () -> Void) {
        veiled = true
        hud.run(.sequence([.wait(forDuration: 0.03), .run { [weak self] in
            guard let self = self else { return }
            guard self.stage?.isDrawn ?? true else { return self.reveal(duration, done) }
            self.veiled = false
            if let s = self.stage {
                NSLog("CHECK dark: built in %d ms, then waited %d ms", Int((s.builtAt - s.resetAt) * 1000), Int((CACurrentMediaTime() - s.builtAt) * 1000))
            }
            self.hud.fade(to: 0, duration: duration, completion: done)
            if self.pauseOwed {
                self.pauseOwed = false
                self.showPause()
            }
        }]))
    }

    /// A call or a swipe home mid-fight shouldn't cost a life.
    @objc private func leftApp() { showPause() }

    /// With the 3D renderer on, the 2D world keeps simulating but is no longer drawn.
    private func enter3D(_ view: SKView) {
        guard stage != nil else { return }
        view.allowsTransparency = true
        backgroundColor = .clear
        isoRoot.isHidden = true
        lightLayer.isHidden = true
        fogLayer.isHidden = true
        let em = makeEmbers(area: CGSize(width: size.width * 1.2, height: size.height * 1.2), color: Palette.of(runData.depth).ember, rate: 7)
        em.zPosition = 600
        em.advanceSimulationTime(5)
        cam.addChild(em)
    }

    override func didChangeSize(_ oldSize: CGSize) {
        super.didChangeSize(oldSize)
        if cam.parent != nil { layoutUI() }
    }

    override func relayout() { layoutUI() }

    override var inMenu: Bool { state != .playing && state != .transition }

    func layoutUI() {
        // Camera children (the HUD) are not affected by camera scale, so the HUD stays at 1:1.
        camBaseScale = clamp(545 / max(size.height, 1), 0.72, 1.6)
        cam.setScale(camBaseScale)
        let insets = view?.safeAreaInsets ?? .zero
        hud.layout(size, insets)
        controls.layout(size, insets)
    }

    // MARK: Input

    override func touchDown(_ t: UITouch) {
        if state == .playing { controls.began(t, t.location(in: hud)) }
    }

    override func touchMove(_ t: UITouch) {
        controls.moved(t, t.location(in: hud))
    }

    override func touchUp(_ t: UITouch) {
        controls.ended(t)
    }

    // MARK: Loop

    override func update(_ currentTime: TimeInterval) {
        super.update(currentTime)
        if Gamepad.shared.pressed.contains(.menu) {
            if state == .playing { showPause() } else if state == .paused { closeOverlay() }
        }
        var dt = CGFloat(lastTime == 0 ? 1.0 / 60.0 : currentTime - lastTime)
        lastTime = currentTime
        dt = min(max(dt, 0), 1.0 / 30.0)
        defer { stage?.sync(self, dt) }
        controls.tick(dt)
        updateCamera(dt)
        updateLighting(dt)
        var big: Enemy? = boss
        if big == nil { big = enemies.first(where: { $0.alive && $0.barName != nil }) }
        hud.refresh(runData, player, big)
        if let p = player {
            controls.setReady(.special, p.specialCD <= 0)
            controls.setReady(.cast, p.castCharges > 0)
            controls.setReady(.dash, p.dashCharges > 0)
            controls.castLabel.text = "\(p.castCharges)"
        }
        robot?.update(self, dt)
        guard state == .playing, !veiled, player != nil, room != nil else { return }
        if hitstop > 0 {
            // Time crawls rather than stops, so a flurry of light hits never looks like dropped frames.
            hitstop -= dt
            dt *= 0.12
        }
        if shot != nil { updateShot(dt) }
        runData.time += Double(dt)
        updatePlayer(dt)
        updateHazards(dt)
        for e in enemies {
            if state != .playing { break }
            e.update(dt, game: self)
        }
        separateEnemies()
        updateProjectiles(dt)
        updatePickups(dt)
        updateTask(dt)
        enemies.removeAll { !$0.alive }
        if state == .playing {
            checkRoomProgress()
            checkDoors()
        }
    }

    func show3D(_ pk: Pickup) {
        guard let s = stage else { return }
        for case let f as SKSpriteNode in pk.children { s.flat(f) }
        if pk.price > 0 {
            s.fixed("pedestal", at: pk.position)
            pk.pedestal?.isHidden = true
        }
        s.overlay(pk.up, height: 0, at: { [weak pk] in pk?.position ?? .zero }, alive: { [weak pk] in pk?.parent != nil }, label: !pk.isCoin)
    }

    /// Keeps the sign over a door or a reward out from under the health bar, the title and the purse, and lets far ones fade.
    func tidy(_ n: SKNode, far: CGFloat) {
        let zoom = max(0.01, cam.xScale)
        let x = (n.position.x - cam.position.x) / zoom, y = (n.position.y - cam.position.y) / zoom
        let top = size.height / 2 - 24
        // The corners hang lower than the title between them; the line slopes from one to the other.
        let left = clamp((-size.width / 2 + 330 - x) / 70, 0, 1), right = clamp((x - size.width / 2 + 210) / 50, 0, 1)
        let line = top - 112 - 34 * max(left, right * 0.4)
        let over = y - line
        if over > 0 { n.position.y = cam.position.y + line * zoom }
        n.alpha = clamp(1.9 - far / 420, 0.35, 1) * clamp(1.6 - over / 90, 0, 1)
    }

    /// Draw order for upright objects: things lower on screen are drawn in front.
    func depthZ(_ p: CGPoint) -> CGFloat { 10 + (8000 - (p.x + p.y)) * 0.0005 }

    /// Joystick input converted to a ground-plane direction.
    var moveInput: CGPoint { groundFromScreen(controls.move) }

    /// Scene-space (screen) position of a ground point, raised by `height`.
    func screenPoint(_ p: CGPoint, height: CGFloat = 0) -> CGPoint {
        if let s = stage { return s.project(p, height * Ground.upright) }
        return isoProject(p) + CGPoint(x: 0, y: height)
    }

    // MARK: Camera

    func clampCam(_ target: CGPoint) -> CGPoint {
        guard let room = room else { return target }
        let vw = size.width * cam.xScale
        let vh = size.height * cam.yScale
        let b = room.bounds
        let left = isoProject(CGPoint(x: b.minX, y: b.maxY)).x - 60
        let right = isoProject(CGPoint(x: b.maxX, y: b.minY)).x + 60
        let bottom = isoProject(CGPoint(x: b.minX, y: b.minY)).y - 60
        let top = isoProject(CGPoint(x: b.maxX, y: b.maxY)).y + Tex.wallH + 30
        var t = target
        t.x = right - left <= vw ? (left + right) / 2 : clamp(t.x, left + vw / 2, right - vw / 2)
        t.y = top - bottom <= vh ? (top + bottom) / 2 : clamp(t.y, bottom + vh / 2, top - vh / 2)
        return t
    }

    func updateCamera(_ dt: CGFloat) {
        guard let p = player else { return }
        // Look slightly ahead of where the player is heading; ease with a frame-rate independent spring.
        let ahead = isoProject(moveInput * 70)
        let target = clampCam(isoProject(p.position) + CGPoint(x: 0, y: 40) + ahead)
        camBase = camBase + (target - camBase) * (1 - exp(-dt * 6.5))
        var off = CGPoint.zero
        shakeTime += dt
        if shakeAmt > 0.2 {
            // Smooth rolling shake instead of per-frame random jitter.
            let t = shakeTime
            off = CGPoint(x: (sin(t * 61) + sin(t * 37 + 1.3)) * 0.5 * shakeAmt,
                          y: (sin(t * 53 + 2.1) + sin(t * 29)) * 0.5 * shakeAmt)
            shakeAmt *= exp(-dt * 9)
        } else {
            shakeAmt = 0
        }
        cam.position = camBase + off
        if zoomPunch > 0.001 {
            zoomPunch *= exp(-dt * 9)
            cam.setScale(camBaseScale * (1 - zoomPunch))
        } else if zoomPunch != 0 {
            zoomPunch = 0
            cam.setScale(camBaseScale)
        }
    }

    func addShake(_ a: CGFloat) { shakeAmt = min(16, max(shakeAmt, a * Settings.shake)) }

    /// Brief camera zoom-in for impact.
    func punch(_ amount: CGFloat) { zoomPunch = min(0.08, max(zoomPunch, amount)) }

    // MARK: Run end

    func recordRunEnd(won: Bool) {
        guard !runRecorded else { return }
        runRecorded = true
        if shot == nil { runData.end(won: won) }
    }

    func goToSanctum() {
        guard let v = view else { return }
        let s = SanctumScene(size: size)
        s.scaleMode = .resizeFill
        v.presentScene(s, transition: .fade(with: .black, duration: 0.8))
    }
}
