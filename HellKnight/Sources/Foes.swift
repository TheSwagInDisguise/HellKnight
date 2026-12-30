import SpriteKit
import UIKit

// Two more creatures for each realm, and the champion that leads them.

// MARK: - Cinder Hound: circles, crouches, then leaps

final class Hound: Enemy {
    enum S { case circle, crouch, leap, land }
    var s = S.circle
    var dir = CGPoint.zero
    var hitDone = false
    var side: CGFloat = 1

    init(depth: Int) {
        super.init(kind: .hound, depth: depth, texture: Tex.imp(), spriteSize: CGSize(width: 52, height: 54), radius: 16, hp: 32, speed: 200)
        useSheet(SpriteData.imp, scale: 1.15)
        rest(UIColor(hex: 0xff7a20))
        timer = rnd(0.8, 1.8)
        side = chance(0.5) ? 1 : -1
        deathColor = UIColor(hex: 0xff7a20)
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func think(_ dt: CGFloat, game: GameScene) {
        let p = game.player.position
        let d = p - position
        timer -= dt
        switch s {
        case .circle:
            let sees = game.room.lineOfSight(position, p)
            if !sees || d.length > 260 {
                moveToward(game.steer(self, p), dt)
            } else {
                let around = CGPoint(x: -d.y, y: d.x).normalized * side
                let pull: CGFloat = d.length < 170 ? -0.7 : 0.25
                let drift = d.normalized * pull
                let was = position
                moveToward(position + (around + drift) * 40, dt, speedMult: 0.85)
                if game.room.blocked(position, radius) { side *= -1; position = was }
            }
            if timer <= 0 && sees && d.length < 270 {
                s = .crouch
                timer = 0.45
                dir = d.normalized
                face(dir)
                windupFlash(0.45)
                sfx(.growl, 0.45)
                animator?.once("attack", duration: 0.83)
                game.telegraphLine(from: position, angle: dir.angle, length: 640 * 0.38 + radius, width: radius * 2, duration: 0.45)
            }
        case .crouch:
            if timer <= 0 {
                s = .leap
                timer = 0.38
                hitDone = false
            }
        case .leap:
            position = position + dir * (640 * dt)
            sprite.position = CGPoint(x: 0, y: sin(clamp(1 - timer / 0.38, 0, 1) * .pi) * 34)
            if !hitDone && position.distance(to: p) < radius + game.player.radius + 3 {
                hitDone = true
                game.hurtPlayer(11 * dmgMult, from: position)
            }
            if timer <= 0 {
                sprite.position = .zero
                s = .land
                timer = 0.55
            }
        case .land:
            if timer <= 0 {
                s = .circle
                side = chance(0.5) ? 1 : -1
                timer = rnd(1.0, 1.9)
            }
        }
    }
}

// MARK: - Slagcaster: lobs molten iron that keeps burning where it lands

final class Slagcaster: Enemy {
    var throwing = false

    init(depth: Int) {
        super.init(kind: .slagcaster, depth: depth, texture: Tex.brute(), spriteSize: CGSize(width: 66, height: 78), radius: 19, hp: 52, speed: 78)
        useSheet(SpriteData.brute, scale: 0.85)
        rest(UIColor(hex: 0xc04a18))
        knockResist = 0.7
        timer = rnd(1.0, 2.2)
        deathColor = UIColor(hex: 0xff6a1a)
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func think(_ dt: CGFloat, game: GameScene) {
        let p = game.player.position
        let d = p - position
        face(d)
        timer -= dt
        if throwing {
            if timer <= 0 {
                throwing = false
                timer = rnd(2.2, 3.2)
                game.lob(from: position, to: game.room.resolve(p, 10), time: 0.75, radius: 72, damage: 13 * dmgMult, color: UIColor(hex: 0xff6a1a), pool: 3.5)
                sfx(.cast, 0.5)
            }
            return
        }
        let dist = d.length
        if dist > 430 {
            moveToward(game.steer(self, p), dt)
        } else if dist < 210 {
            position = position - d.normalized * (moveSpeed * dt)
        }
        if timer <= 0 && dist < 520 {
            throwing = true
            timer = 0.7
            windupFlash(0.7)
            animator?.once("attack", duration: 1.0)
        }
    }
}

// MARK: - Bonecrawler: burrows, then bursts out beneath you

final class Crawler: Enemy {
    enum S { case chase, jab, dig, under, rise, rest }
    var s = S.chase
    var dir = CGPoint.zero
    var digCD = rnd(1.0, 2.5)
    var dust: CGFloat = 0
    static let burst: CGFloat = 66

    init(depth: Int) {
        super.init(kind: .crawler, depth: depth, texture: Tex.imp(), spriteSize: CGSize(width: 58, height: 46), radius: 17, hp: 40, speed: 145)
        useSheet(SpriteData.imp, scale: 1.15)
        rest(UIColor(hex: 0x9ad080))
        timer = rnd(0.4, 1.0)
        deathColor = UIColor(hex: 0x9dff6e)
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func think(_ dt: CGFloat, game: GameScene) {
        let p = game.player.position
        let d = p - position
        timer -= dt
        digCD -= dt
        switch s {
        case .chase:
            moveToward(game.steer(self, p), dt)
            if d.length < 88 && timer <= 0 {
                s = .jab
                timer = 0.40
                dir = d.normalized
                face(dir)
                windupFlash(0.40)
                animator?.once("attack", duration: 0.70)
                game.telegraphLine(from: position, angle: dir.angle, length: 105, width: 52, duration: 0.40)
            } else if digCD <= 0 && d.length > 130 {
                s = .dig
                timer = 0.30
                animator?.once("dig", duration: 0.30)
                game.burst(at: position, color: UIColor(hex: 0x6a6048), count: 10, speed: 130)
                sfx(.dig, 0.6)
            }
        case .jab:
            if timer <= 0 {
                if game.player.position.near(segmentFrom: position, angle: dir.angle, length: 105, half: 26 + game.player.radius * 0.5) {
                    game.hurtPlayer(11 * dmgMult, from: position)
                }
                s = .rest
                timer = 0.55
            }
        case .dig:
            if timer <= 0 {
                s = .under
                timer = 1.1
                buried = true
                alpha = 0
            }
        case .under:
            position = position + d.normalized * (min(330 * dt, d.length))
            dust -= dt
            if dust <= 0 {
                dust = 0.07
                game.burst(at: position, color: UIColor(hex: 0x6a6048), count: 2, speed: 70, size: 8, life: 0.45)
            }
            // Committed once the ring shows: it marks exactly what the eruption hits.
            if timer <= 0 || d.length < 6 && timer < 0.6 {
                position = game.room.resolve(position, radius)
                s = .rise
                timer = 0.62
                game.telegraphCircle(at: position, radius: Crawler.burst, duration: 0.62)
            }
        case .rise:
            if timer <= 0 {
                buried = false
                alpha = 1
                animator?.once("burst", duration: 0.35)
                game.explosion(at: position, radius: Crawler.burst, damage: 13 * dmgMult, hostile: true, color: deathColor)
                s = .rest
                timer = 0.7
                digCD = rnd(3.0, 5.0)
            }
        case .rest:
            if timer <= 0 {
                s = .chase
                timer = rnd(0.3, 0.7)
            }
        }
    }
}

// MARK: - Grave Warden: a wall you have to walk around

final class Warden: Enemy {
    enum S { case advance, raise, recover }
    var s = S.advance
    static let reach: CGFloat = 64, blow: CGFloat = 78

    init(depth: Int) {
        super.init(kind: .warden, depth: depth, texture: Tex.brute(), spriteSize: CGSize(width: 74, height: 96), radius: 23, hp: 95, speed: 82)
        useSheet(SpriteData.brute)
        rest(UIColor(hex: 0x8a8a60))
        knockResist = 0.35
        timer = rnd(0.6, 1.4)
        deathColor = UIColor(hex: 0x9dff6e)
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func guardFactor(_ dir: CGPoint) -> CGFloat {
        s == .advance && stun <= 0 && chillTime <= 0 && blocks(dir) ? 0.2 : 1
    }

    override func think(_ dt: CGFloat, game: GameScene) {
        let p = game.player.position
        let d = p - position
        timer -= dt
        switch s {
        case .advance:
            // Turns slowly behind the shield, so quick feet get round the side.
            let goal = game.steer(self, p) - position
            turn(to: d.length < 200 ? d.angle : goal.angle, rate: 2.3, dt)
            if d.length > 70 { position = position + goal.normalized * (moveSpeed * dt) }
            if timer <= 0 && d.length < 125 && abs(angleDiff(d.angle, heading)) < 0.7 {
                s = .raise
                timer = 0.65
                windupFlash(0.65)
                animator?.once("attack", duration: 1.0)
                game.telegraphCircle(at: position + CGPoint(angle: heading, length: Warden.reach), radius: Warden.blow, duration: 0.65)
            }
        case .raise:
            if timer <= 0 {
                game.explosion(at: position + CGPoint(angle: heading, length: Warden.reach), radius: Warden.blow, damage: 17 * dmgMult, hostile: true, color: UIColor(hex: 0xb8b090))
                s = .recover
                timer = 0.85
            }
        case .recover:
            if timer <= 0 {
                s = .advance
                timer = rnd(0.9, 1.6)
            }
        }
    }
}

// MARK: - Void Stalker: vanishes, then cuts from behind

final class Stalker: Enemy {
    enum S { case prowl, gone, poise, cut, rest }
    var s = S.prowl
    var dir = CGPoint.zero
    var hitDone = false
    var side: CGFloat = 1
    var to = CGPoint.zero

    init(depth: Int) {
        super.init(kind: .stalker, depth: depth, texture: Tex.priest(), spriteSize: CGSize(width: 54, height: 84), radius: 16, hp: 42, speed: 125)
        useSheet(SpriteData.priest)
        rest(UIColor(hex: 0x6a70c8))
        timer = rnd(1.0, 2.2)
        side = chance(0.5) ? 1 : -1
        deathColor = UIColor(hex: 0x8a7cff)
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func think(_ dt: CGFloat, game: GameScene) {
        let p = game.player.position
        let d = p - position
        timer -= dt
        switch s {
        case .prowl:
            if d.length > 330 || !game.room.lineOfSight(position, p) {
                moveToward(game.steer(self, p), dt)
            } else {
                let around = CGPoint(x: -d.y, y: d.x).normalized * side
                let back: CGFloat = d.length < 220 ? -0.6 : 0
                let way = (around + d.normalized * back).normalized
                position = position + way * (moveSpeed * 0.7 * dt)
                face(d)
                if chance(dt * 0.5) { side *= -1 }
            }
            if timer <= 0 {
                s = .gone
                timer = 0.55
                buried = true
                run(.fadeOut(withDuration: 0.15))
                game.burst(at: position, color: deathColor, count: 14, speed: 120)
                sfx(.dash, 0.5)
                // Behind the knight if there is floor there, otherwise to one side.
                let back = game.player.facing + .pi
                to = p
                for off in [0, 0.8, -0.8, 1.6, -1.6, 3.1] as [CGFloat] {
                    let at = p + CGPoint(angle: back + off, length: 112)
                    if !game.room.blocked(at, radius) && game.room.lineOfSight(at, p) { to = at; break }
                }
            }
        case .gone:
            if timer <= 0.2 && position != to {
                position = game.room.resolve(to, radius)
                to = position
                face(p - position)
                game.burst(at: position, color: deathColor, count: 10, speed: 90)
            }
            if timer <= 0 {
                buried = false
                removeAllActions()
                alpha = 1
                s = .poise
                timer = 0.50
                dir = d.normalized
                face(dir)
                windupFlash(0.50)
                animator?.once("attack", duration: 0.75)
                game.telegraphLine(from: position, angle: dir.angle, length: 170, width: 64, duration: 0.50)
            }
        case .poise:
            if timer <= 0 {
                s = .cut
                timer = 0.12
                hitDone = false
                sfx(.swing, 0.6)
            }
        case .cut:
            position = position + dir * (100 / 0.12 * dt)
            if !hitDone && p.near(segmentFrom: position, angle: dir.angle, length: 62, half: 32 + game.player.radius * 0.5) {
                hitDone = true
                game.hurtPlayer(15 * dmgMult, from: position)
            }
            if timer <= 0 {
                s = .rest
                timer = 0.8
            }
        case .rest:
            if timer <= 0 {
                s = .prowl
                timer = rnd(1.6, 2.8)
            }
        }
    }
}

// MARK: - Gloom Eye: a beam that sweeps the room

final class GloomEye: Enemy {
    var line: SKSpriteNode?
    var aiming = false
    var aim: CGFloat = 0
    var phase = rnd(0, 6)

    init(depth: Int) {
        super.init(kind: .gloomeye, depth: depth, texture: Tex.wisp(), spriteSize: CGSize(width: 58, height: 84), radius: 20, hp: 50, speed: 72)
        useSheet(SpriteData.wisp, scale: 1.3)
        rest(UIColor(hex: 0x7a50ff))
        flies = true
        timer = rnd(1.2, 2.4)
        shadowNode.alpha = 0.5
        deathColor = UIColor(hex: 0x7a50ff)
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func think(_ dt: CGFloat, game: GameScene) {
        let p = game.player.position
        let d = p - position
        phase += dt
        timer -= dt
        if aiming {
            // Follows you until the last moment, then holds: that is the moment to step aside.
            if timer > 0.28 {
                aim = d.angle
                face(d)
                line?.zRotation = aim
                line?.xScale = game.reach(from: position, angle: aim) / 600
            }
            if timer <= 0 {
                aiming = false
                line = nil
                timer = rnd(2.0, 3.0)
                game.beam(from: position, angle: aim, half: 15, damage: 15 * dmgMult, color: deathColor)
            }
            return
        }
        face(d)
        if d.length > 380 || !game.room.lineOfSight(position, p) {
            position = position + d.normalized * (moveSpeed * dt)
        } else {
            let sway: CGFloat = moveSpeed * 0.6 * sin(phase * 0.7) * dt
            position = position + CGPoint(x: -d.y, y: d.x).normalized * sway
            if d.length < 220 { position = position - d.normalized * (moveSpeed * dt) }
        }
        if timer <= 0 && d.length < 560 && game.room.lineOfSight(position, p) {
            aiming = true
            timer = 0.9
            aim = d.angle
            windupFlash(0.9)
            sfx(.charge, 0.5)
            animator?.once("attack", duration: 0.9)
            line = game.telegraphLine(from: position, angle: aim, length: 600, width: 30, duration: 0.9)
            line?.xScale = game.reach(from: position, angle: aim) / 600
        }
    }
}

// MARK: - Champions: one leads the fifth chamber of every realm

final class Champion: Enemy {
    enum Move { case pounce, spit, slam, rush, beams, ring, blink }
    enum Step { case wind, go, rest }
    static let names = ["Ashmaw, the Furnace Hound", "Ser Morrow, the Gatekeeper", "Nhal, the Many-Eyed"]

    let title: String
    let color: UIColor
    let realm: Int
    var move: Move?
    var last: Move?
    var step = Step.wind
    var idle: CGFloat = 1.4
    var count = 0
    var dir = CGPoint.zero
    var hitDone = false
    var called = false
    var angles: [CGFloat] = []

    init(depth: Int) {
        let d = min(max(depth, 0), 2)
        realm = d
        title = Champion.names[d]
        let cols: [UInt32] = [0xff7a20, 0x9dff6e, 0x8a6cff]
        color = UIColor(hex: cols[d])
        let body: [CGFloat] = [34, 32, 36], life: [CGFloat] = [440, 400, 380], pace: [CGFloat] = [150, 88, 80], big: [CGFloat] = [2.3, 1.45, 2.2]
        super.init(kind: .champion, depth: depth, texture: Tex.brute(), spriteSize: CGSize(width: 110, height: 130), radius: body[d], hp: life[d], speed: pace[d])
        let sheets: [SheetInfo] = [SpriteData.imp, SpriteData.brute, SpriteData.wisp]
        useSheet(sheets[d], scale: big[d])
        rest(color)
        flies = d == 2
        knockResist = 0
        showsBar = false
        deathColor = color
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override var barName: String? { title }
    override var isLarge: Bool { true }
    var shortName: String { title.components(separatedBy: ",").first ?? title }
    private var hurt: Bool { hp < maxHp * 0.5 }

    override func guardFactor(_ dir: CGPoint) -> CGFloat {
        realm == 1 && (move == nil || move == .rush) && stun <= 0 && blocks(dir) ? 0.3 : 1
    }

    override func think(_ dt: CGFloat, game: GameScene) {
        let p = game.player.position
        let d = p - position
        if hurt && !called {
            called = true
            sfx(.roar, 0.6)
            game.addShake(6)
            let packs: [[EnemyKind]] = [[.hound, .hound], [.crawler, .crawler], [.stalker]]
            let help = packs[realm]
            for k in help { game.spawnEnemy(k, at: game.room.randomOpenPoint(margin: 40, avoid: p, minDist: 200)) }
        }
        timer -= dt
        guard let m = move else {
            idle -= dt
            if realm == 1 {
                let goal = game.steer(self, p) - position
                turn(to: d.length < 220 ? d.angle : goal.angle, rate: 2.0, dt)
                if d.length > 95 { position = position + goal.normalized * (moveSpeed * dt) }
            } else {
                face(d)
                if d.length > (realm == 0 ? 170 : 300) { moveToward(realm == 2 ? p : game.steer(self, p), dt) }
            }
            if idle <= 0 { choose(game) }
            return
        }
        switch m {
        case .pounce:
            switch step {
            case .wind:
                if timer <= 0 { step = .go; timer = 0.42; hitDone = false }
            case .go:
                position = position + dir * (760 * dt)
                sprite.position = CGPoint(x: 0, y: sin(clamp(1 - timer / 0.42, 0, 1) * .pi) * 55)
                if !hitDone && position.distance(to: p) < radius + game.player.radius {
                    hitDone = true
                    game.hurtPlayer(16 * dmgMult, from: position)
                }
                if timer <= 0 {
                    sprite.position = .zero
                    game.addShake(5)
                    game.addPool(at: game.room.resolve(position, radius), radius: 58, life: 3, damage: 6 * dmgMult, color: color)
                    sfx(.slam, 0.5)
                    step = .rest
                    timer = 0.25
                }
            case .rest:
                if timer <= 0 {
                    count -= 1
                    if count > 0 { windPounce(game) } else { finish() }
                }
            }
        case .rush:
            switch step {
            case .wind:
                if timer <= 0 { step = .go; timer = 0.75; hitDone = false; loopOverride = "charge" }
            case .go:
                let next = position + dir * (620 * dt)
                let res = game.room.resolve(next, radius)
                position = res
                if !hitDone && position.distance(to: p) < radius + game.player.radius + 2 {
                    hitDone = true
                    game.hurtPlayer(20 * dmgMult, from: position)
                }
                if res.distance(to: next) > 0.5 {       // baited into a wall: open to a beating
                    game.addShake(8)
                    game.burst(at: position, color: UIColor(hex: 0xb0a090), count: 14, speed: 240)
                    sfx(.slam, 0.6)
                    finish()
                    stun = 1.6
                } else if timer <= 0 { finish() }
            case .rest:
                finish()
            }
        case .spit, .ring:
            if timer <= 0 {
                let fan = m == .spit
                let n: Int = fan ? (hurt ? 9 : 7) : (hurt ? 20 : 16)
                let gap: CGFloat = fan ? 1.3 / CGFloat(n - 1) : 2 * .pi / CGFloat(n)
                let start: CGFloat = fan ? d.angle - 0.65 : CGFloat(count) * 0.2
                let speed: CGFloat = (fan ? 250 : 190) + 15 * CGFloat(realm)
                for i in 0..<n {
                    game.enemyOrb(from: position, angle: start + gap * CGFloat(i), speed: speed, damage: 9 * dmgMult, color: color)
                }
                face(d)
                sfx(.orbs, 0.9)
                count -= 1
                timer = 0.55
                if count <= 0 { finish() }
            }
        case .slam:
            if step == .wind, timer <= 0 {
                game.addShake(8)
                sfx(.slam, 0.7)
                step = .rest
                timer = 0.9
            } else if step == .rest, timer <= 0 { finish() }
        case .beams:
            if step == .wind, timer <= 0 {
                for a in angles { game.beam(from: position, angle: a, half: 17, damage: 16 * dmgMult, color: color) }
                game.addShake(5)
                step = .rest
                timer = 0.5
            } else if step == .rest, timer <= 0 {
                count -= 1
                if count > 0 { windBeams(game) } else { finish() }
            }
        case .blink:
            if step == .wind, timer <= 0 {
                position = game.room.randomOpenPoint(margin: 50, avoid: p, minDist: 260)
                run(.fadeIn(withDuration: 0.2))
                buried = false
                game.burst(at: position, color: color, count: 16, speed: 160)
                finish()
                idle = 0.35
            }
        }
    }

    private func choose(_ game: GameScene) {
        let far = position.distance(to: game.player.position) > 330
        let known: [[Move]] = [[.pounce, .spit], far ? [.rush] : [.slam, .rush], [.beams, .ring, .blink]]
        var options = known[realm]
        if options.count > 1 { options.removeAll { $0 == last } }
        let m = options.randomElement() ?? .ring
        move = m
        last = m
        step = .wind
        switch m {
        case .pounce:
            count = hurt ? 3 : 2
            windPounce(game)
        case .rush:
            dir = (game.player.position - position).normalized
            face(dir)
            timer = 0.75
            windupFlash(0.75)
            game.telegraphLine(from: position, angle: dir.angle, length: 620 * 0.75 + radius, width: radius * 2, duration: 0.75)
        case .spit:
            count = hurt ? 3 : 2
            timer = 0.5
            windupFlash(0.5)
            sfx(.growl, 0.7)
        case .ring:
            count = hurt ? 4 : 3
            timer = 0.6
            windupFlash(0.6)
            loopOverride = "cast"
        case .slam:
            // A line of blows marching away from him.
            timer = 0.65
            windupFlash(0.65)
            face(game.player.position - position)
            animator?.once("attack", duration: 1.0)
            for i in 0..<(hurt ? 4 : 3) {
                let at = position + CGPoint(angle: heading, length: 78 + CGFloat(i) * 115)
                if game.room.cellAt(at) == .void { break }
                game.delayedExplosion(at: at, radius: 84, delay: 0.65 + 0.2 * CGFloat(i), damage: 18 * dmgMult, color: color)
            }
        case .beams:
            count = hurt ? 3 : 2
            windBeams(game)
        case .blink:
            timer = 0.4
            buried = true
            run(.fadeOut(withDuration: 0.2))
            game.burst(at: position, color: color, count: 16, speed: 160)
            sfx(.portal, 0.4)
        }
    }

    private func windPounce(_ game: GameScene) {
        step = .wind
        timer = 0.5
        dir = (game.player.position - position).normalized
        face(dir)
        windupFlash(0.5)
        sfx(.growl, 0.6)
        animator?.once("attack", duration: 0.92)
        game.telegraphLine(from: position, angle: dir.angle, length: 760 * 0.42 + radius, width: radius * 2, duration: 0.5)
    }

    private func windBeams(_ game: GameScene) {
        step = .wind
        timer = 0.8
        let a = (game.player.position - position).angle
        face(CGPoint(angle: a, length: 1))
        let gap: CGFloat = count % 2 == 0 ? 0.42 : 0.3
        angles = hurt ? [a - 2 * gap, a - gap, a, a + gap, a + 2 * gap] : [a - gap, a, a + gap]
        windupFlash(0.8)
        sfx(.charge, 0.7)
        animator?.once("attack", duration: 0.8)
        for b in angles { game.telegraphLine(from: position, angle: b, length: game.reach(from: position, angle: b), width: 34, duration: 0.8) }
    }

    private func finish() {
        loopOverride = nil
        move = nil
        idle = hurt ? 0.8 : 1.2
    }
}

// MARK: - Things they leave in the room

/// Slag still burning on the floor. The ring is the exact edge of what burns.
final class FirePool: SKNode {
    let radius: CGFloat
    let damage: CGFloat
    var life: CGFloat
    var tick: CGFloat = 0.35

    init(radius: CGFloat, life: CGFloat, damage: CGFloat, color: UIColor) {
        self.radius = radius
        self.life = life
        self.damage = damage
        super.init()
        zPosition = 2.5
        for (tex, k, a) in [(Tex.glow(), 2.5, 0.95), (Tex.glow(), 1.3, 0.8), (Tex.teleCircle(), 2, 0.8)] as [(SKTexture, CGFloat, CGFloat)] {
            let s = SKSpriteNode(texture: tex, size: CGSize(width: radius * k, height: radius * k))
            if tex !== Tex.teleCircle() {
                s.color = k > 2 ? color : UIColor(hex: 0xffd080)
                s.colorBlendFactor = 1
                s.blendMode = .add
                s.run(.repeatForever(.sequence([.fadeAlpha(to: a * 0.6, duration: 0.3), .fadeAlpha(to: a, duration: 0.25)])))
            }
            s.alpha = a
            addChild(s)
        }
    }

    required init?(coder aDecoder: NSCoder) { fatalError("init(coder:) has not been implemented") }
}

extension CGPoint {
    /// Whether this point is within `half` of a line running `length` from a start.
    func near(segmentFrom a: CGPoint, angle: CGFloat, length: CGFloat, half: CGFloat) -> Bool {
        let u = CGPoint(angle: angle, length: 1)
        let d = self - a
        let t = clamp(d.x * u.x + d.y * u.y, 0, length)
        return distance(to: a + u * t) < half
    }
}

extension GameScene {
    /// How far a beam travels before stone stops it.
    func reach(from p: CGPoint, angle: CGFloat) -> CGFloat {
        let u = CGPoint(angle: angle, length: 1)
        var t: CGFloat = 20
        while t < 900 && !room.shotBlocked(p + u * t) { t += 12 }
        return t
    }

    func beam(from p: CGPoint, angle: CGFloat, half: CGFloat, damage: CGFloat, color: UIColor) {
        let len = reach(from: p, angle: angle)
        for (w, c, a) in [(2.6, color, 0.45), (1.0, color, 0.95), (0.4, UIColor.white, 0.95)] as [(CGFloat, UIColor, CGFloat)] {
            let s = SKSpriteNode(color: c, size: CGSize(width: len, height: half * 2 * w))
            s.anchorPoint = CGPoint(x: 0, y: 0.5)
            s.position = p
            s.zRotation = angle
            s.zPosition = 45
            s.blendMode = .add
            s.alpha = a
            world.addChild(s)
            stage?.flat(s, raise: 24)
            s.run(.sequence([.group([.fadeOut(withDuration: 0.32), .scaleY(to: 0.2, duration: 0.32)]), .removeFromParent()]))
        }
        for f in [0.15, 0.5, 0.85] as [CGFloat] {
            flashLight(at: p + CGPoint(angle: angle, length: len * f), radius: 240, color: color, alpha: 0.8, duration: 0.35)
        }
        burst(at: p + CGPoint(angle: angle, length: len), color: color, count: 10, speed: 180)
        sfx(.beam, 0.7)
        if let pl = player, pl.position.near(segmentFrom: p, angle: angle, length: len, half: half + pl.radius * 0.5) {
            hurtPlayer(damage, from: p)
        }
    }

    /// A slow, high throw at a marked spot. It can't be struck down, only stepped away from.
    func lob(from p: CGPoint, to q: CGPoint, time: CGFloat, radius: CGFloat, damage: CGFloat, color: UIColor, pool: CGFloat) {
        let pr = spawnProjectile(at: p, vel: (q - p) * (1 / time), damage: damage, hostile: true, texture: Tex.orb(), size: CGSize(width: 40, height: 40), radius: 15, color: color, life: time)
        pr.lob = (time, { [weak self] in
            guard let self = self else { return }
            self.explosion(at: q, radius: radius, damage: damage, hostile: true, color: color)
            self.addPool(at: q, radius: radius * 0.8, life: pool, damage: damage * 0.45, color: color)
        })
        telegraphCircle(at: q, radius: radius, duration: time)
    }

    func addPool(at p: CGPoint, radius: CGFloat, life: CGFloat, damage: CGFloat, color: UIColor) {
        let f = FirePool(radius: radius, life: life, damage: damage, color: color)
        f.position = p
        world.addChild(f)
        for case let s as SKSpriteNode in f.children { stage?.flat(s) }
        pools.append(f)
        let l = addLight(at: p, height: 30, radius: 220, color: color, alpha: 0.7, flicker: true)
        l.run(.sequence([.wait(forDuration: TimeInterval(life)), .fadeOut(withDuration: 0.3), .removeFromParent()]))
    }

    func updatePools(_ dt: CGFloat) {
        guard let p = player else { return }
        for f in pools {
            f.life -= dt
            f.tick -= dt
            if f.tick <= 0 {
                f.tick = 0.5
                if p.dashTime <= 0 && p.position.distance(to: f.position) < f.radius { hurtPlayer(f.damage, from: nil) }
            }
            if f.life <= 0 { f.run(.sequence([.fadeOut(withDuration: 0.25), .removeFromParent()])) }
        }
        pools.removeAll { $0.life <= 0 }
    }

    func championDefeated(_ c: Champion) {
        let souls = 8 + 5 * c.realm
        runData.souls += souls
        Feats.add("champions")
        hud.banner("\(c.shortName) Falls", "+\(souls) souls", color: UIColor(hex: 0xffd090))
        sfx(.explode, 0.8)
        sfx(.roar, 0.5)
        addShake(10)
        hitstop = 0.2
        Haptics.heavy()
        for i in 0..<6 {
            let coin = Pickup(reward: nil, coinValue: 6 + 3 * c.realm)
            coin.position = room.resolve(c.position + CGPoint(angle: CGFloat(i) * .pi / 3, length: 46), 10)
            coin.zPosition = 4
            world.addChild(coin)
            pickups.append(coin)
            show3D(coin)
        }
        healPlayer(runData.maxHp * 0.1)
    }
}
