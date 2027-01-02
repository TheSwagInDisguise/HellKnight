import SpriteKit
import UIKit

extension GameScene {

    // MARK: - Reward collection

    func collect(_ r: Reward, completion: @escaping () -> Void) {
        let at = player.position
        switch r {
        case .boon(let pat):
            sfx(.boon)
            showBoonChoice(pat, completion: completion)
        case .anvil:
            sfx(.boon)
            showAnvilChoice(completion: completion)
        case .heart:
            runData.maxHp += 25
            runData.hp += 25
            floatText("+25 Max Health", at: at, color: UIColor(hex: 0xff5060), size: 18)
            completion()
        case .gold:
            let g = runData.goldGain(Int(rnd(55, 85)) + 25 * runData.depth)
            runData.gold += g
            floatText("+\(g) Gold", at: at, color: Ink.gold, size: 18)
            completion()
        case .souls:
            let s = 12 + 8 * runData.depth
            runData.souls += s
            floatText("+\(s) Soul Shards", at: at, color: UIColor(hex: 0xb79cff), size: 18)
            completion()
        case .heal:
            healPlayer(runData.maxHp * 0.35)
            completion()
        case .relic:
            sfx(.boon)
            showRelicChoice(completion: completion)
        case .rest:
            healPlayer(runData.maxHp * 0.4)
            floatText("Restored", at: at, height: 110, color: Reward.rest.color, size: 18)
            sfx(.boon)
            completion()
        case .altar:
            sfx(.boon)
            showAltarChoice(completion: completion)
        case .shop, .boss, .elite:
            completion()
        }
    }

    func showBoonChoice(_ pat: Patron, completion: @escaping () -> Void) {
        var kinds: [Boon.Kind] = Slot.allCases.map { Boon.Kind.slot($0, pat) }
        for pa in Passive.allCases where pa.patron == pat {
            kinds.append(.passive(pa))
        }
        kinds.shuffle(using: &Fate.dice)
        let count = runData.hasRelic(.die) ? 4 : 3
        kinds = Array(kinds.prefix(count))
        // Two patrons' joint boon takes the last place.
        if let d = runData.duosOpen(with: pat).randomElement(using: &Fate.dice), shot != nil || Fate.chance(0.4 + runData.luck) { kinds[kinds.count - 1] = .duo(d) }
        var cards: [ChoiceCard] = []
        for k in kinds {
            var boon = Boon(kind: k, rarity: Rarity.roll(luck: runData.luck))
            var sub = boon.slotName
            switch k {
            case .slot(let s, _):
                if let cur = runData.slots[s] {
                    if cur.patron == pat {
                        boon.rarity = Rarity(rawValue: min(3, max(boon.rarity.rawValue, cur.rarity.rawValue + 1))) ?? .legendary
                        sub += " · Upgrade"
                    } else {
                        sub += " · Replaces \(cur.title)"
                    }
                }
            case .passive(let pa):
                if let cur = runData.passives[pa] {
                    boon.rarity = Rarity(rawValue: min(3, max(boon.rarity.rawValue, cur.rawValue + 1))) ?? .legendary
                    sub += " · Upgrade"
                }
            case .duo:
                break
            }
            let b = boon
            var tag = b.rarity.name.uppercased(), tint = b.rarity.color, shade = pat.color
            if case .duo(let d) = k {
                tag = "UNITED"
                tint = d.color
                shade = d.color
            }
            cards.append(ChoiceCard(tag: tag, title: b.title, sub: sub, desc: b.desc,
                                    color: tint, accent: shade, icon: .boon(pat)) { [weak self] in
                self?.applyBoon(b)
                completion()
            })
        }
        showChoices(title: pat.name, subtitle: "\u{201C}\(Story.greeting(pat, run: runData))\u{201D}", accent: pat.color, cards: cards, voice: .of(pat))
    }

    func applyBoon(_ b: Boon) {
        switch b.kind {
        case .duo(let d):
            runData.duos.append(d)
            Feats.add("duos")
        case .slot(let s, _):
            runData.slots[s] = b
        case .passive(let pa):
            runData.passives[pa] = b.rarity
            if pa == .vitality {
                let add = 20 * b.rarity.mult
                runData.maxHp += add
                runData.hp += add
            }
        }
        if let p = player {
            burst(at: p.position, color: b.patron.color, count: 24, speed: 220)
            shockwave(at: p.position, radius: 90, color: b.patron.color)
        }
    }

    func showAnvilChoice(completion: @escaping () -> Void) {
        let opts = AnvilOption.all.filter { !($0.once && runData.anvilTaken.contains($0.id)) }.shuffled(using: &Fate.dice).prefix(3)
        var cards: [ChoiceCard] = []
        for o in opts {
            cards.append(ChoiceCard(tag: "HELLFORGE", title: o.title, sub: "Weapon Tempering", desc: o.desc,
                                    color: UIColor(hex: 0xffb060), accent: UIColor(hex: 0xff8a40), icon: .anvil) { [weak self] in
                guard let self = self else { return }
                o.apply(self.runData)
                self.runData.anvilTaken.insert(o.id)
                if let p = self.player {
                    self.burst(at: p.position, color: UIColor(hex: 0xffa040), count: 24, speed: 220)
                }
                completion()
            })
        }
        showChoices(title: "Hellforge Anvil", subtitle: "Temper your \(runData.arms.name)", accent: UIColor(hex: 0xffa040), cards: cards)
    }

    func showRelicChoice(completion: @escaping () -> Void) {
        let options = Relic.allCases.filter { !runData.hasRelic($0) && $0.isOpen }.shuffled(using: &Fate.dice).prefix(3)
        if options.isEmpty {
            runData.souls += 30
            completion()
            return
        }
        var cards: [ChoiceCard] = []
        for rel in options {
            cards.append(ChoiceCard(tag: "RELIC", title: rel.name, sub: "Lasts for the whole run", desc: rel.desc,
                                    color: Reward.relic.color, accent: rel.color, icon: .relic) { [weak self] in
                guard let self = self else { return }
                self.runData.addRelic(rel)
                if let p = self.player {
                    self.burst(at: p.position, color: rel.color, count: 26, speed: 240)
                    self.shockwave(at: p.position, radius: 100, color: rel.color)
                }
                self.hud.banner(rel.name, "Relic claimed", color: rel.color, small: true)
                completion()
            })
        }
        showChoices(title: "Choose a Relic", subtitle: "Spoils of the elite chamber.", accent: Reward.relic.color, cards: cards)
    }

    func showAltarChoice(completion: @escaping () -> Void) {
        let offers = Bargain.all.filter { $0.available(runData) }.shuffled(using: &Fate.dice).prefix(2)
        var cards: [ChoiceCard] = []
        for b in offers {
            cards.append(ChoiceCard(tag: "BARGAIN", title: b.title, sub: b.gain, desc: "Price: " + b.cost,
                                    color: Reward.altar.color, accent: Reward.altar.color, icon: .altar) { [weak self] in
                guard let self = self else { return }
                b.apply(self.runData)
                if b.title == "Blood Price" {
                    let pat = Patron.allCases.randomElement(using: &Fate.dice) ?? .pyre
                    var kinds: [Boon.Kind] = Slot.allCases.map { Boon.Kind.slot($0, pat) }
                    for pa in Passive.allCases where pa.patron == pat { kinds.append(.passive(pa)) }
                    if let k = kinds.randomElement(using: &Fate.dice) {
                        let boon = Boon(kind: k, rarity: .legendary)
                        self.applyBoon(boon)
                        self.hud.banner(boon.title, "Legendary boon of \(pat.short)", color: Rarity.legendary.color, small: true)
                    }
                }
                if let p = self.player {
                    self.splat(at: p.position, size: 90, color: Ink.blood, alpha: 0.8, fade: 8)
                    self.burst(at: p.position, color: Reward.altar.color, count: 24, speed: 220)
                }
                sfx(.roar, 0.5)
                completion()
            })
        }
        cards.append(ChoiceCard(tag: "REFUSE", title: "Walk Away", sub: "Keep what you have", desc: "Leave the altar untouched. Nothing is lost, nothing is gained.",
                                color: Ink.boneDark, accent: Ink.boneDark, icon: nil) {
            completion()
        })
        showChoices(title: "Cursed Altar", subtitle: "A voice offers power, at a price.", accent: Reward.altar.color, cards: cards)
    }

    // MARK: - Generic overlays

    private func makeOverlay() -> SKNode {
        let o = SKNode()
        o.zPosition = 500
        let dim = SKSpriteNode(color: UIColor(white: 0, alpha: 0.9), size: CGSize(width: size.width + 60, height: size.height + 60))
        o.addChild(dim)
        let v = SKSpriteNode(texture: Tex.inkVignette(), size: CGSize(width: size.width * 1.05, height: size.height * 1.1))
        v.zPosition = 0.1
        o.addChild(v)
        return o
    }

    private func addHeading(_ o: SKNode, _ title: String, _ subtitle: String, color: UIColor, y: CGFloat) {
        let fs = min(28, size.width * 0.036)
        let sh = makeLabel(title.uppercased(), size: fs, color: Ink.black, font: Font.title, kern: 4)
        sh.position = CGPoint(x: 2, y: y - 2)
        sh.zPosition = 1
        o.addChild(sh)
        let t = makeLabel(title.uppercased(), size: fs, color: color, font: Font.title, kern: 4)
        t.position = CGPoint(x: 0, y: y)
        t.zPosition = 1.1
        o.addChild(t)
        let d = SKSpriteNode(texture: Tex.divider(320), size: CGSize(width: 320, height: 6))
        d.position = CGPoint(x: 0, y: y - 20)
        d.zPosition = 1
        o.addChild(d)
        if !subtitle.isEmpty {
            let st = makeLabel(subtitle, size: 14, color: Ink.bone.withAlphaComponent(0.85), font: Font.medium)
            st.numberOfLines = 2
            st.preferredMaxLayoutWidth = size.width * 0.82
            st.position = CGPoint(x: 0, y: y - 38)
            st.zPosition = 1
            o.addChild(st)
        }
    }

    func showChoices(title: String, subtitle: String, accent: UIColor, cards: [ChoiceCard], voice: Voice? = nil) {
        state = .choosing
        controls.reset()
        let W = size.width
        let H = size.height
        let o = makeOverlay()
        addHeading(o, title, subtitle, color: accent, y: H / 2 - 28)

        let n = CGFloat(max(cards.count, 1))
        let gap: CGFloat = 16
        // The one who offers stands to the left, where the screen is wide enough to spare the room.
        let stand: CGFloat = voice != nil && W > 780 ? 170 : 0
        let cw = min(220, (W - 60 - stand - (n - 1) * gap) / n)
        if let v = voice {
            let tall = min(H - 90, 350)
            let face = SKSpriteNode(texture: v.face, size: CGSize(width: tall * 0.8, height: tall))
            face.anchorPoint = CGPoint(x: 0.5, y: 0)
            face.position = CGPoint(x: -W / 2 + (stand > 0 ? 150 : 90), y: -H / 2 - 6)
            face.zPosition = 0.5
            let to: CGFloat = stand > 0 ? 1 : 0.4
            face.alpha = 0
            face.run(.fadeAlpha(to: to, duration: 0.35))
            o.addChild(face)
        }
        let ch = min(250, H - 110)
        let small = cw < 190
        for (i, c) in cards.enumerated() {
            let x = (CGFloat(i) - (n - 1) / 2) * (cw + gap) + stand / 2
            let b = Button("", size: CGSize(width: cw, height: ch), texture: Tex.card(cw, ch, accent: c.color, glow: c.accent)) { [weak self] in
                self?.closeOverlay()
                c.action()
            }
            b.priority = 10
            b.position = CGPoint(x: x, y: -40)
            b.zPosition = 2
            let top = ch / 2
            if let r = c.icon {
                let s = SKSpriteNode(texture: Tex.icon(r), size: CGSize(width: 40, height: 40))
                s.position = CGPoint(x: 0, y: top - 34)
                s.zPosition = 2
                b.addChild(s)
            }
            let tag = makeLabel(c.tag, size: 9, color: c.color, font: Font.bold, kern: 2.5)
            tag.position = CGPoint(x: 0, y: top - 68)
            tag.zPosition = 2
            b.addChild(tag)
            let tl = makeLabel(c.title, size: small ? 15 : 17, color: .white, font: Font.title)
            tl.numberOfLines = 2
            tl.preferredMaxLayoutWidth = cw - 20
            tl.position = CGPoint(x: 0, y: top - 88)
            tl.zPosition = 2
            b.addChild(tl)
            let sl = makeLabel(c.sub, size: 11, color: c.accent, font: Font.bold)
            sl.numberOfLines = 2
            sl.preferredMaxLayoutWidth = cw - 22
            sl.verticalAlignmentMode = .top
            sl.position = CGPoint(x: 0, y: top - 120)
            sl.zPosition = 2
            b.addChild(sl)
            let dl = makeLabel(c.desc, size: small ? 12 : 13.5, color: Ink.bone.withAlphaComponent(0.92), font: Font.medium)
            dl.numberOfLines = 0
            dl.lineBreakMode = .byWordWrapping
            dl.preferredMaxLayoutWidth = cw - 26
            dl.verticalAlignmentMode = .top
            dl.position = CGPoint(x: 0, y: top - 146)
            dl.zPosition = 2
            b.addChild(dl)
            o.addChild(b)
            b.alpha = 0
            b.setScale(0.85)
            b.run(.sequence([
                .wait(forDuration: 0.1 * Double(i)),
                .group([.fadeIn(withDuration: 0.2), .scale(to: 1, duration: 0.2)]),
            ]))
        }
        hud.addChild(o)
        overlay = o
        hud.pauseButton.isHidden = true
    }

    func closeOverlay() {
        overlay?.removeFromParent()
        overlay = nil
        hud.pauseButton.isHidden = false
        Audio.shared.ducked = false
        if state == .choosing || state == .paused { state = .playing }
    }

    func showPause() {
        guard state == .playing else { return }
        // A room that is still loading has to finish first, or it would stop behind the dark.
        if veiled {
            pauseOwed = true
            return
        }
        state = .paused
        Audio.shared.ducked = true
        controls.reset()
        let W = size.width
        let H = size.height
        let o = makeOverlay()
        addHeading(o, "PAUSED", "", color: Ink.bone, y: H / 2 - 30)

        let carried = runData.slots.count + runData.passives.count + runData.duos.count + runData.relics.count
        let pw = carried > 14 ? min(860, W - 110) : min(560, W - 60)
        let ph = H - 150
        let panel = SKSpriteNode(texture: Tex.panel(pw, ph), size: CGSize(width: pw + 8, height: ph + 8))
        panel.position = CGPoint(x: 0, y: -8)
        panel.zPosition = 1
        o.addChild(panel)

        let head = makeLabel("\(runData.arms.name)  ·  Damage x\(String(format: "%.2f", runData.damageMult))  ·  Souls \(runData.soulsEarned)  ·  Revives \(runData.revives)", size: 14, color: Ink.bone, font: Font.medium)
        head.position = CGPoint(x: 0, y: ph / 2 - 22)
        head.zPosition = 2
        panel.addChild(head)
        var items: [(icon: SKTexture, tint: UIColor?, text: String, color: UIColor)] = []
        for s in Slot.allCases {
            if let b = runData.slots[s] { items.append((Tex.icon(.boon(b.patron)), nil, "\(s.name): \(b.title)", b.rarity.color)) }
        }
        for pa in Passive.allCases {
            if let r = runData.passives[pa] { items.append((Tex.icon(.boon(pa.patron)), nil, pa.name, r.color)) }
        }
        for du in runData.duos { items.append((Tex.icon(.boon(du.pair.first ?? .pyre)), nil, carried > 14 ? du.name : "\(du.name) (\(du.pair.map { $0.short }.joined(separator: " & ")))", du.color)) }
        for rel in runData.relics { items.append((Tex.icon(.relic), rel.color, rel.name, Ink.bone)) }
        if items.isEmpty {
            let l = makeLabel("No boons yet. Clear chambers to earn them.", size: 14, color: Ink.bone, font: Font.medium)
            l.zPosition = 2
            panel.addChild(l)
        }
        // As many columns as it takes to keep every line on the panel.
        let room = ph - 56, least: CGFloat = 19
        let cols = max(items.count > 7 ? 2 : 1, Int((CGFloat(items.count) * least / room).rounded(.up)))
        let rows = max(1, (items.count + cols - 1) / cols)
        let step = min(26, room / CGFloat(rows)), wide = (pw - 40) / CGFloat(cols)
        for (i, it) in items.enumerated() {
            let n = SKNode()
            n.position = CGPoint(x: -pw / 2 + 20 + CGFloat(i / rows) * wide, y: ph / 2 - 50 - CGFloat(i % rows) * step)
            n.zPosition = 2
            let ic = SKSpriteNode(texture: it.icon, size: CGSize(width: step * 0.85, height: step * 0.85))
            ic.position = CGPoint(x: step / 2, y: 0)
            if let t = it.tint { ic.color = t; ic.colorBlendFactor = 0.3 }
            n.addChild(ic)
            let l = makeLabel(it.text, size: min(14, step * 0.62), color: it.color, font: Font.medium, align: .left)
            l.position = CGPoint(x: step + 6, y: 0)
            if l.frame.width > wide - step - 12 { l.setScale((wide - step - 12) / l.frame.width) }
            n.addChild(l)
            panel.addChild(n)
        }

        let resume = Button("Resume", size: CGSize(width: 170, height: 44), fontSize: 18) { [weak self] in
            self?.closeOverlay()
        }
        resume.priority = 10
        resume.zPosition = 3
        resume.position = CGPoint(x: -276, y: -H / 2 + 40)
        o.addChild(resume)
        let options = Button("Settings", size: CGSize(width: 170, height: 44), fontSize: 15) { [weak self] in self?.showSettings() }
        options.priority = 10
        options.zPosition = 3
        options.position = CGPoint(x: -92, y: -H / 2 + 40)
        o.addChild(options)
        let leave = Button("Save & Leave", size: CGSize(width: 170, height: 44), fontSize: 15) { [weak self] in
            guard let self = self, let v = self.view else { return }
            let s = TitleScene(size: self.size)
            s.scaleMode = .resizeFill
            v.presentScene(s, transition: .fade(with: .black, duration: 0.6))
        }
        leave.priority = 10
        leave.zPosition = 3
        leave.position = CGPoint(x: 92, y: -H / 2 + 40)
        o.addChild(leave)
        let quit = Button("Abandon Run", size: CGSize(width: 170, height: 44), accent: Ink.blood, fontSize: 15) { [weak self] in
            guard let self = self else { return }
            self.recordRunEnd(won: false)
            self.goToSanctum()
        }
        quit.priority = 10
        quit.zPosition = 3
        quit.position = CGPoint(x: 276, y: -H / 2 + 40)
        // Four across, squeezed on the smallest phones.
        let fit = min(1, (W - 30) / 730)
        for b in [resume, options, leave, quit] {
            b.position.x *= fit
            b.setScale(fit)
        }
        o.addChild(quit)
        hud.addChild(o)
        overlay = o
        hud.pauseButton.isHidden = true
    }

    /// Settings take the place of the pause screen, and hand back to it.
    func showSettings() {
        overlay?.removeFromParent()
        let o = makeOverlay()
        let back: () -> Void = { [weak self] in
            guard let self = self else { return }
            self.overlay?.removeFromParent()
            self.overlay = nil
            self.state = .playing
            self.showPause()
        }
        let p = SettingsPanel(size: size, inGame: true, onChange: { [weak self] in self?.layoutUI() }, onEdit: { [weak self] in
            self?.editPads { self?.layoutUI() }
        }, onClose: back)
        p.zPosition = 2
        o.addChild(p)
        hud.addChild(o)
        overlay = o
    }

    // MARK: - Death & victory

    func playerDied() {
        state = .dead
        controls.reset()
        sfx(.playerHurt)
        Audio.shared.play(.silence)
        sfx(.defeat, 0.9)
        if let p = player {
            burst(at: p.position, color: Ink.blood, count: 40, speed: 300)
            splat(at: p.position, size: 140, color: Ink.blood, alpha: 0.9, fade: 30)
            p.die()
            p.run(.sequence([.wait(forDuration: 1.0), .fadeAlpha(to: 0.6, duration: 0.5)]))
        }
        recordRunEnd(won: false)
        hud.run(.sequence([.wait(forDuration: 1.4), .run { [weak self] in self?.showEndScreen(won: false) }]))
    }

    func victory() {
        guard state == .playing || state == .choosing else { return }
        state = .victory
        controls.reset()
        runData.souls += 100
        Audio.shared.play(.silence)
        sfx(.victory)
        recordRunEnd(won: true)
        showEndScreen(won: true)
    }

    func showEndScreen(won: Bool) {
        overlay?.removeFromParent()
        let W = size.width
        let H = size.height
        let o = makeOverlay()
        let pw = min(560, W - 60)
        let ph = min(300, H - 60)
        let panel = SKSpriteNode(texture: Tex.panel(pw, ph), size: CGSize(width: pw + 8, height: ph + 8))
        panel.zPosition = 1
        o.addChild(panel)
        let title = won ? (runData.lap > 0 ? "DESCENT \(runData.lap + 1) BROKEN" : "YOU ESCAPED THE ABYSS") : "SLAIN"
        let tcol = won ? Ink.gold : Ink.blood.scaled(1.3)
        let t = makeLabel(title, size: won ? 26 : 42, color: tcol, font: Font.title, kern: won ? 4 : 10)
        t.position = CGPoint(x: 0, y: ph / 2 - 46)
        t.zPosition = 2
        o.addChild(t)
        let d = SKSpriteNode(texture: Tex.divider(300), size: CGSize(width: 300, height: 6))
        d.position = CGPoint(x: 0, y: ph / 2 - 76)
        d.zPosition = 2
        o.addChild(d)
        let pal = Palette.of(runData.depth)
        let sub = won ? "The thrones of the deep lie broken behind you... for now."
                      : (runData.lap > 0 ? "Descent \(runData.lap + 1): you" : "You") + " fell in the \(pal.name), chamber \(runData.room + 1)."
        let s = makeLabel(sub, size: 16, color: Ink.bone, font: Font.medium)
        s.numberOfLines = 2
        s.preferredMaxLayoutWidth = pw - 40
        s.position = CGPoint(x: 0, y: ph / 2 - 102)
        s.zPosition = 2
        o.addChild(s)
        let stats = makeLabel("Time \(RunRecord.clock(runData.time))   ·   Foes slain \(runData.kills)   ·   Soul Shards earned \(runData.soulsEarned)   ·   Total \(Meta.shared.data.souls)",
                              size: 14, color: UIColor(hex: 0xb79cff), font: Font.bold)
        stats.position = CGPoint(x: 0, y: ph / 2 - 136)
        stats.zPosition = 2
        o.addChild(stats)
        let tipText = won ? "Your Soul Shards are safe in the Sanctum. Go on against far stronger foes, or rest."
            : runData.daily > 0 ? "Daily Descent score \(runData.score(won: won))   ·   Best today \(Meta.shared.data.daily.best)"
            : runData.heat > 0
            ? "Heat \(runData.heat) Vows multiplied your Soul Shards by \(String(format: "%.2f", Meta.heatMult(runData.heat)))x."
            : "Spend Soul Shards at the Altar of Embers, or take Vows for greater rewards."
        let tip = makeLabel(tipText, size: 13,
                            color: Ink.boneDark, font: Font.medium)
        tip.position = CGPoint(x: 0, y: ph / 2 - 160)
        tip.zPosition = 2
        o.addChild(tip)
        let b = Button("Return to the Sanctum", size: CGSize(width: 270, height: 48), fontSize: 17) { [weak self] in
            self?.goToSanctum()
        }
        b.priority = 10
        b.zPosition = 3
        b.position = CGPoint(x: won ? -128 : 0, y: -ph / 2 + 44)
        if won { b.setScale(0.88) }
        o.addChild(b)
        if won {
            let on = Button("Descend Deeper", size: CGSize(width: 250, height: 48), accent: Ink.blood, fontSize: 17) { [weak self] in
                guard let self = self, let v = self.view else { return }
                self.runData.deeper()
                sfx(.door)
                let g = GameScene(size: self.size, runData: self.runData)
                g.scaleMode = .resizeFill
                v.presentScene(g, transition: .fade(with: .black, duration: 0.8))
            }
            on.priority = 10
            on.zPosition = 3
            on.setScale(0.88)
            on.position = CGPoint(x: 128, y: -ph / 2 + 44)
            o.addChild(on)
        }
        o.alpha = 0
        o.run(.fadeIn(withDuration: 0.5))
        hud.addChild(o)
        overlay = o
        hud.pauseButton.isHidden = true
    }
}
