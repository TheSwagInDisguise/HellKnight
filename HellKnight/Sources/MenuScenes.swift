import SpriteKit
import UIKit

/// Shared gothic backdrop: dark gradient glow, embers, and an engraved vignette.
private func addBackdrop(to scene: SKScene, glowColor: UIColor) {
    let W = scene.size.width
    let H = scene.size.height
    let glow = SKSpriteNode(texture: Tex.glow(), size: CGSize(width: W * 1.4, height: H * 1.2))
    glow.color = glowColor
    glow.colorBlendFactor = 1
    glow.blendMode = .add
    glow.alpha = 0.35
    glow.position = CGPoint(x: 0, y: -H * 0.55)
    scene.addChild(glow)
    glow.run(.repeatForever(.sequence([.fadeAlpha(to: 0.22, duration: 1.8), .fadeAlpha(to: 0.4, duration: 1.8)])))

    let em = makeEmbers(area: CGSize(width: W, height: 30), color: UIColor(hex: 0xff8a3a), rate: 24)
    em.position = CGPoint(x: 0, y: -H / 2)
    em.particleSpeed = 60
    em.particleLifetime = 7
    em.advanceSimulationTime(6)
    scene.addChild(em)

    let v = SKSpriteNode(texture: Tex.inkVignette(), size: CGSize(width: W * 1.05, height: H * 1.1))
    v.zPosition = 50
    scene.addChild(v)
}

// MARK: - Title

final class TitleScene: BaseScene {
    private var leaving = false
    private var showSettings = ShotMode.name == "settings"

    override func didMove(to view: SKView) {
        anchorPoint = CGPoint(x: 0.5, y: 0.5)
        backgroundColor = UIColor(hex: 0x070504)
        Audio.shared.play(.sanctum)
        Audio.shared.ducked = false
        build()
    }

    override func didChangeSize(_ oldSize: CGSize) {
        super.didChangeSize(oldSize)
        if view != nil { build() }
    }

    override func relayout() { build() }

    func build() {
        removeAllChildren()
        let W = size.width
        let H = size.height
        // Key art rendered from the game's own 3D models; the 2D look keeps its original title.
        if RenderMode.is3D {
            let tex = SKTexture(imageNamed: "title_art.jpg")
            let ts = tex.size()
            let k = max(W / max(1, ts.width), H / max(1, ts.height))
            let art = SKSpriteNode(texture: tex, size: CGSize(width: ts.width * k, height: ts.height * k))
            // Pinned to the top, so the helm is never cropped.
            art.position = CGPoint(x: 0, y: H / 2 - art.size.height / 2)
            art.zPosition = -5
            addChild(art)
            let shade = SKSpriteNode(texture: Tex.glow(), size: CGSize(width: W * 1.7, height: H * 1.15))
            shade.color = UIColor(hex: 0x070504)
            shade.colorBlendFactor = 1
            shade.position = CGPoint(x: 0, y: -H * 0.42)
            shade.zPosition = -4
            addChild(shade)
        }
        addBackdrop(to: self, glowColor: Ink.blood)
        if showSettings {
            let dim = SKSpriteNode(color: UIColor(white: 0, alpha: 0.7), size: CGSize(width: W + 60, height: H + 60))
            dim.zPosition = 55
            addChild(dim)
            let p = SettingsPanel(size: size, inGame: false, onChange: {}, onEdit: { [weak self] in self?.editPads {} }, onClose: { [weak self] in
                self?.showSettings = false
                self?.build()
            })
            p.zPosition = 60
            addChild(p)
            return
        }
        if !RenderMode.is3D {
            addSpriteKnight(H)
        }

        let fs = min(76, W * 0.1)
        let ty = RenderMode.is3D ? -H * 0.17 : -H * 0.12
        let shadow = makeLabel("HELLKNIGHT", size: fs, color: Ink.blood, font: Font.title, kern: fs * 0.18)
        shadow.position = CGPoint(x: 3, y: ty - 3)
        shadow.zPosition = 2
        addChild(shadow)
        let title = makeLabel("HELLKNIGHT", size: fs, color: Ink.bone, font: Font.title, kern: fs * 0.18)
        title.position = CGPoint(x: 0, y: ty)
        title.zPosition = 3
        addChild(title)
        let div = SKSpriteNode(texture: Tex.divider(min(420, W * 0.6)), size: CGSize(width: min(420, W * 0.6), height: 6))
        div.position = CGPoint(x: 0, y: ty - fs * 0.5)
        div.zPosition = 3
        addChild(div)
        let sub = makeLabel("A DESCENT THROUGH THE BURNING ABYSS", size: 12, color: Ink.boneDark, font: Font.bold, kern: 3)
        sub.position = CGPoint(x: 0, y: ty - fs * 0.5 - 22)
        sub.zPosition = 3
        let saved = RunStore.load()
        if saved == nil { addChild(sub) }      // the Continue button stands here
        let tap = makeLabel(saved == nil ? "TOUCH TO BEGIN" : "OR TOUCH ANYWHERE FOR THE SANCTUM", size: saved == nil ? 14 : 10, color: Ink.bone, font: Font.bold, kern: saved == nil ? 4 : 2)
        tap.position = CGPoint(x: 0, y: saved == nil ? -H * 0.38 : -H / 2 + 20)
        tap.zPosition = 3
        addChild(tap)
        tap.run(.repeatForever(.sequence([.fadeAlpha(to: 0.3, duration: 0.9), .fadeAlpha(to: 1, duration: 0.9)])))
        if let run = saved {
            let go = Button("Continue", size: CGSize(width: 270, height: 46), accent: Ink.blood, fontSize: 17) { [weak self] in self?.leave(to: { GameScene(size: $0, runData: run) }) }
            go.label.position.y = 7
            let sub = makeLabel(RunStore.place(run), size: 11, color: Ink.gold, font: Font.medium)
            sub.position = CGPoint(x: 0, y: -12)
            sub.zPosition = 1
            go.addChild(sub)
            go.zPosition = 60
            go.position = CGPoint(x: 0, y: -H / 2 + 56)
            addChild(go)
        }
        let set = Button("Settings", size: CGSize(width: 130, height: 34), fontSize: 12) { [weak self] in
            guard let self = self, !self.leaving else { return }
            self.showSettings = true
            self.build()
        }
        set.zPosition = 60
        set.position = CGPoint(x: W / 2 - 120, y: -H / 2 + 44)
        addChild(set)
    }

    private func leave(to make: (CGSize) -> BaseScene) {
        guard !leaving, let v = view else { return }
        leaving = true
        sfx(.door)
        let s = make(size)
        s.scaleMode = .resizeFill
        v.presentScene(s, transition: .fade(with: .black, duration: 0.8))
    }

    private func addSpriteKnight(_ H: CGFloat) {
        let halo = SKSpriteNode(texture: Tex.glow(), size: CGSize(width: 260, height: 260))
        halo.color = Ink.blood
        halo.colorBlendFactor = 1
        halo.blendMode = .add
        halo.alpha = 0.45
        halo.position = CGPoint(x: 0, y: H * 0.17)
        addChild(halo)
        // Summoning circle on the "floor" under the knight (flattened, spinning inside).
        let floorNode = SKNode()
        floorNode.position = CGPoint(x: 0, y: H * 0.17 - 62)
        floorNode.yScale = 0.42
        addChild(floorNode)
        let sig = SKSpriteNode(texture: Tex.sigil(), size: CGSize(width: 300, height: 300))
        sig.color = Ink.blood
        sig.colorBlendFactor = 1
        sig.alpha = 0.35
        floorNode.addChild(sig)
        sig.run(.repeatForever(.rotate(byAngle: .pi * 2, duration: 40)))
        let kInfo = Player.sheetInfo(WeaponKind(rawValue: Meta.shared.data.weapon) ?? .blade)
        let kSheet = SpriteSheet.get(kInfo)
        let knight = SKSpriteNode(texture: kSheet.frames("idle").first,
                                  size: CGSize(width: kInfo.frame.width * 1.7, height: kInfo.frame.height * 1.7))
        knight.run(.repeatForever(.animate(with: kSheet.frames("idle"), timePerFrame: 0.12)))
        knight.anchorPoint = kInfo.anchor
        knight.position = CGPoint(x: 0, y: H * 0.17 - 62)
        knight.zPosition = 1
        addChild(knight)
        knight.run(.repeatForever(.sequence([.moveBy(x: 0, y: 6, duration: 1.4), .moveBy(x: 0, y: -6, duration: 1.4)])))
    }

    override func touchDown(_ t: UITouch) {
        guard !showSettings else { return }
        leave(to: { SanctumScene(size: $0) })
    }

    override func padConfirm() {
        if !showSettings { leave(to: { SanctumScene(size: $0) }) }
    }
}

// MARK: - Sanctum hub (meta progression + weapon select)

final class SanctumScene: BaseScene {
    var showVows = ShotMode.name == "vows"
    private var sureNew = false
    private var showChronicle = ShotMode.name == "chronicle"
    enum Page { case none, feats, daily }
    private var leaf: Page = ShotMode.name == "feats" ? .feats : (ShotMode.name == "daily" ? .daily : .none)
    var page = 0
    var sureDaily = false

    func open(_ p: Page) {
        leaf = p
        page = 0
        sureDaily = false
        build()
    }

    override func didMove(to view: SKView) {
        anchorPoint = CGPoint(x: 0.5, y: 0.5)
        backgroundColor = UIColor(hex: 0x080504)
        Audio.shared.play(.sanctum)
        Audio.shared.ducked = false
        // The Keeper has something to say once after each descent, and before the first.
        let d = Meta.shared.data
        if ShotMode.name == "talk" || (ShotMode.name == nil && RunStore.load() == nil && d.met["keeper.run"] != d.runs) {
            Meta.shared.data.met["keeper.run"] = d.runs
            speech = Story.next(.keeper)
        }
        build()
    }

    private var speech: [String]?

    override func didChangeSize(_ oldSize: CGSize) {
        super.didChangeSize(oldSize)
        if view != nil { build() }
    }

    override func relayout() { build() }

    func build() {
        removeAllChildren()
        if let s = speech {
            let t = TalkPanel(size: size, voice: .keeper, pages: s) { [weak self] in
                self?.speech = nil
                self?.build()
            }
            addChild(t)
        }
        let meta = Meta.shared
        let W = size.width
        let H = size.height
        let safe = view?.safeAreaInsets ?? .zero
        let L = -W / 2 + safe.left + 18
        let R = W / 2 - safe.right - 18
        let T = H / 2 - 16
        let B = -H / 2 + max(safe.bottom, 6) + 8
        addBackdrop(to: self, glowColor: UIColor(hex: 0xff4a10))

        let title = makeLabel("SANCTUM OF ASH", size: 22, color: Ink.bone, font: Font.title, kern: 5)
        title.position = CGPoint(x: 0, y: T - 6)
        title.zPosition = 10
        addChild(title)
        let div = SKSpriteNode(texture: Tex.divider(260), size: CGSize(width: 260, height: 6))
        div.position = CGPoint(x: 0, y: T - 24)
        div.zPosition = 10
        addChild(div)
        let soulIcon = SKSpriteNode(texture: Tex.icon(.souls), size: CGSize(width: 22, height: 22))
        soulIcon.position = CGPoint(x: R - 8, y: T - 6)
        soulIcon.zPosition = 10
        addChild(soulIcon)
        let souls = makeLabel("\(meta.data.souls) Soul Shards", size: 15, color: UIColor(hex: 0xc2aaff), font: Font.heavy, align: .right)
        souls.position = CGPoint(x: R - 24, y: T - 6)
        souls.zPosition = 10
        addChild(souls)
        if showVows {
            buildVows(W: W, H: H, T: T, B: B)
            return
        }
        if showChronicle {
            buildChronicle(T: T, B: B)
            return
        }
        if leaf == .feats { return buildFeats(T: T, B: B) }
        if leaf == .daily { return buildDaily(T: T, B: B) }
        let book = Button("Chronicle", size: CGSize(width: 110, height: 28), fontSize: 11) { [weak self] in
            self?.showChronicle = true
            self?.build()
        }
        book.position = CGPoint(x: L + 55, y: T - 6)
        book.zPosition = 10
        addChild(book)
        let feats = Button("Feats · \(meta.data.feats.count)/\(Feat.all.count)", size: CGSize(width: 112, height: 28), fontSize: 11) { [weak self] in self?.open(.feats) }
        feats.position = CGPoint(x: L + 172, y: T - 6)
        feats.zPosition = 10
        addChild(feats)

        let colW = (R - L - 24) / 2
        let leftX = L + colW / 2
        let rightX = R - colW / 2
        let panelTop = T - 36
        let panelH = panelTop - B
        for x in [leftX, rightX] {
            let p = SKSpriteNode(texture: Tex.panel(colW + 10, panelH, fillAlpha: 0.75), size: CGSize(width: colW + 10, height: panelH))
            p.position = CGPoint(x: x, y: B + panelH / 2)
            p.zPosition = 5
            addChild(p)
        }

        // Left: armament
        let h1 = makeLabel("ARMAMENT", size: 12, color: Ink.boneDark, font: Font.bold, kern: 3)
        h1.position = CGPoint(x: leftX, y: panelTop - 20)
        h1.zPosition = 10
        addChild(h1)
        let selected = WeaponKind(rawValue: meta.data.weapon) ?? .blade
        let bh: CGFloat = min(34, (panelH - 46 - 98 - 52) / 4 - 5)
        let third = (colW - 30 - 12) / 3
        for (i, w) in WeaponKind.allCases.enumerated() {
            let sel = w == selected
            let b = Button("", size: CGSize(width: third, height: bh), accent: sel ? Ink.blood : nil, fontSize: 15) { [weak self] in
                meta.data.weapon = w.rawValue
                meta.save()
                self?.build()
            }
            let ic = SKSpriteNode(texture: Tex.weapon(w))
            ic.size = w == .fists ? CGSize(width: 22, height: 22) : CGSize(width: 54, height: 12)
            ic.alpha = sel ? 1 : 0.5
            ic.zPosition = 2
            b.addChild(ic)
            b.position = CGPoint(x: leftX + (CGFloat(i) - 1) * (third + 6), y: panelTop - 46)
            b.zPosition = 10
            addChild(b)
        }
        // Three versions of the chosen weapon; the later two are bought once with Soul Shards.
        let current = meta.held(selected)
        for (i, f) in selected.forms.enumerated() {
            let mine = meta.owns(selected, i)
            let sel = i == current
            let b = Button(f.name, size: CGSize(width: colW - 30, height: bh), accent: sel ? Ink.blood : nil, fontSize: 13) { [weak self] in
                if meta.take(selected, i) {
                    sfx(mine ? .ui : .boon)
                    self?.build()
                }
            }
            b.enabled = mine || meta.data.souls >= f.cost
            b.label.position.x = -(colW - 30) / 2 + 16
            b.label.horizontalAlignmentMode = .left
            if !sel {
                b.label.fontColor = Ink.boneDark
                setKerned(b.label, f.name.uppercased(), kern: 1.2)
            }
            let note = makeLabel(sel ? "IN HAND" : (mine ? "TAKE UP" : "\(f.cost)"), size: mine ? 9 : 13, color: mine ? Ink.boneDark : UIColor(hex: 0xc2aaff), font: Font.heavy, align: .right)
            note.position = CGPoint(x: (colW - 30) / 2 - (mine ? 14 : 34), y: 0)
            note.zPosition = 2
            b.addChild(note)
            if !mine {
                let soul = SKSpriteNode(texture: Tex.icon(.souls), size: CGSize(width: 16, height: 16))
                soul.position = CGPoint(x: (colW - 30) / 2 - 20, y: 0)
                soul.zPosition = 2
                b.addChild(soul)
            }
            b.position = CGPoint(x: leftX, y: panelTop - 46 - CGFloat(i + 1) * (bh + 5))
            b.zPosition = 10
            addChild(b)
        }
        let blurbTop = panelTop - 46 - 3 * (bh + 5) - bh / 2 - 8
        let blurb = makeLabel(selected.form(current).blurb, size: 12, color: Ink.bone.withAlphaComponent(0.85), font: Font.medium)
        blurb.numberOfLines = 0
        blurb.preferredMaxLayoutWidth = colW - 30
        blurb.verticalAlignmentMode = .top
        blurb.position = CGPoint(x: leftX, y: blurbTop)
        blurb.zPosition = 10
        addChild(blurb)

        // With a run waiting, going on with it is the main choice; a new one asks first, since it ends the old one.
        let saved = RunStore.load()
        let wide = saved == nil ? colW - 30 : (colW - 38) * 0.6
        let start = Button(saved == nil ? "BEGIN DESCENT" : "CONTINUE", size: CGSize(width: wide, height: 46), accent: Ink.blood, fontSize: 19) { [weak self] in
            self?.startRun(saved)
        }
        start.position = CGPoint(x: saved == nil ? leftX : leftX - (colW - 30 - wide) / 2, y: B + 34)
        if let run = saved {
            let w = colW - 38 - wide
            let fresh = Button(sureNew ? "End old run?" : "New run", size: CGSize(width: w, height: 46), accent: sureNew ? UIColor(hex: 0xff7a2a) : nil, fontSize: 13) { [weak self] in
                guard let self = self else { return }
                if self.sureNew {
                    run.end(won: false)
                    self.startRun(nil)
                } else {
                    self.sureNew = true
                    self.build()
                }
            }
            fresh.position = CGPoint(x: leftX + (colW - 30 - w) / 2, y: B + 34)
            fresh.zPosition = 10
            addChild(fresh)
        }
        start.zPosition = 10
        addChild(start)
        start.run(.repeatForever(.sequence([.scale(to: 1.03, duration: 0.8), .scale(to: 1, duration: 0.8)])))

        let heat = meta.heat
        let vowText = heat > 0 ? "Vows · Heat \(heat)" : "Vows · Heat 0"
        let half = (colW - 38) / 2
        let day = Button(meta.data.daily.day == Trial.today ? "Daily · \(meta.data.daily.best)" : "Daily · New", size: CGSize(width: half, height: 32),
                         accent: meta.data.daily.day == Trial.today ? nil : UIColor(hex: 0xffb060), fontSize: 12) { [weak self] in self?.open(.daily) }
        day.position = CGPoint(x: leftX - half / 2 - 4, y: B + 80)
        day.zPosition = 10
        addChild(day)
        let vows = Button(vowText, size: CGSize(width: half, height: 32), accent: heat > 0 ? UIColor(hex: 0xff7a2a) : nil,
                          fontSize: 12) { [weak self] in
            self?.showVows = true
            self?.build()
        }
        vows.position = CGPoint(x: leftX + half / 2 + 4, y: B + 80)
        vows.zPosition = 10
        addChild(vows)

        // Right: Altar of Embers
        let h2 = makeLabel("ALTAR OF EMBERS", size: 12, color: Ink.boneDark, font: Font.bold, kern: 3)
        h2.position = CGPoint(x: rightX, y: panelTop - 20)
        h2.zPosition = 10
        addChild(h2)
        let ups = MetaUpgrade.allCases
        let top = panelTop - 36
        let avail = top - (B + 8)
        let rowH = min(44, avail / CGFloat(ups.count))
        let btnW: CGFloat = 62
        let inner = colW - 24
        for (i, u) in ups.enumerated() {
            let y = top - rowH * (CGFloat(i) + 0.5)
            let rank = meta.rank(u)
            let maxed = rank >= u.maxRank
            let cost = u.cost(rank)
            if i > 0 {
                let sep = SKSpriteNode(color: UIColor(white: 1, alpha: 0.07), size: CGSize(width: inner, height: 1))
                sep.position = CGPoint(x: rightX, y: y + rowH / 2)
                sep.zPosition = 9
                addChild(sep)
            }
            let name = makeLabel(u.title, size: min(14, rowH * 0.37),
                                 color: maxed ? Ink.gold : Ink.bone, font: Font.bold, align: .left)
            for r in 0..<u.maxRank {
                let pip = SKSpriteNode(texture: Tex.gem(r < rank ? 0xb79cff : 0x3a3448), size: CGSize(width: 9, height: 9))
                pip.position = CGPoint(x: rightX + inner / 2 - btnW - 14 - CGFloat(u.maxRank - 1 - r) * 10, y: y + rowH * 0.17)
                pip.zPosition = 10
                addChild(pip)
            }
            name.position = CGPoint(x: rightX - inner / 2, y: y + rowH * 0.17)
            name.zPosition = 10
            addChild(name)
            let eff = makeLabel(u.effect, size: min(12, rowH * 0.3), color: Ink.boneDark, font: Font.medium, align: .left)
            eff.position = CGPoint(x: rightX - inner / 2, y: y - rowH * 0.2)
            eff.zPosition = 10
            addChild(eff)
            let b = Button(maxed ? "MAX" : "\(cost)", size: CGSize(width: btnW, height: max(22, rowH - 8)),
                           accent: UIColor(hex: 0xb79cff), fontSize: min(14, rowH * 0.38)) { [weak self] in
                if meta.buy(u) {
                    sfx(.boon)
                    self?.build()
                }
            }
            b.enabled = !maxed && meta.data.souls >= cost
            b.position = CGPoint(x: rightX + inner / 2 - btnW / 2, y: y)
            b.zPosition = 10
            addChild(b)
        }
    }

    /// Every descent remembered: the last few runs, and the fastest escape with each weapon.
    func buildChronicle(T: CGFloat, B: CGFloat) {
        let data = Meta.shared.data
        let pw = min(680, size.width - 60)
        let ph = T - B - 30
        let cy = B + ph / 2
        let inner = pw - 44
        let panel = SKSpriteNode(texture: Tex.panel(pw, ph, fillAlpha: 0.85), size: CGSize(width: pw + 8, height: ph + 8))
        panel.position = CGPoint(x: 0, y: cy)
        panel.zPosition = 5
        addChild(panel)
        func put(_ text: String, _ x: CGFloat, _ y: CGFloat, _ fs: CGFloat, _ c: UIColor, _ font: String, _ al: SKLabelHorizontalAlignmentMode = .left) {
            let l = makeLabel(text, size: fs, color: c, font: font, align: al)
            l.position = CGPoint(x: x, y: y)
            l.zPosition = 10
            addChild(l)
        }
        var y = cy + ph / 2 - 24
        put("Descents \(data.runs)   ·   Escapes \(data.wins)   ·   Best Heat \(data.bestHeat)", 0, y, 14, Ink.bone, Font.heavy, .center)
        y -= 26
        for (i, w) in WeaponKind.allCases.enumerated() {
            let x = (CGFloat(i) - 1) * inner / 3
            put(w.name, x, y, 11, Ink.boneDark, Font.bold, .center)
            let best = data.bestTimes["\(w.rawValue)"]
            put(best.map { RunRecord.clock($0) } ?? "—", x, y - 17, 16, best == nil ? Ink.boneDark : Ink.gold, Font.heavy, .center)
        }
        y -= 40
        let foot = B + 54
        let rowH: CGFloat = 25
        let rows = max(1, Int((y - foot) / rowH))
        if data.history.isEmpty { put("No descents yet. The page is waiting.", 0, y - 24, 13, Ink.boneDark, Font.medium, .center) }
        for (i, r) in data.history.prefix(rows).enumerated() {
            let ry = y - rowH * (CGFloat(i) + 0.5)
            let sep = SKSpriteNode(color: UIColor(white: 1, alpha: 0.07), size: CGSize(width: inner, height: 1))
            sep.position = CGPoint(x: 0, y: ry + rowH / 2)
            sep.zPosition = 9
            addChild(sep)
            put(r.title, -inner / 2, ry, 13, r.won ? Ink.gold : Ink.bone, Font.bold)
            put(r.fate, -inner / 2 + inner * 0.27, ry, 12, r.won ? Ink.gold : Ink.boneDark, Font.medium)
            put((r.heat > 0 ? "Heat \(r.heat)   " : "") + "\(r.kills) slain", inner / 2 - 62, ry, 12, Ink.boneDark, Font.medium, .right)
            put(RunRecord.clock(r.time), inner / 2, ry, 13, Ink.bone, Font.heavy, .right)
        }
        let done = Button("Done", size: CGSize(width: 180, height: 38), accent: Ink.blood, fontSize: 15) { [weak self] in
            self?.showChronicle = false
            self?.build()
        }
        done.position = CGPoint(x: 0, y: B + 26)
        done.zPosition = 10
        addChild(done)
    }

    func buildVows(W: CGFloat, H: CGFloat, T: CGFloat, B: CGFloat) {
        let meta = Meta.shared
        let pw = min(640, W - 60)
        let ph = T - B - 30
        let cy = B + ph / 2
        let panel = SKSpriteNode(texture: Tex.panel(pw, ph, fillAlpha: 0.85), size: CGSize(width: pw + 8, height: ph + 8))
        panel.position = CGPoint(x: 0, y: cy)
        panel.zPosition = 5
        addChild(panel)

        let heat = meta.heat
        let head = makeLabel("VOWS OF TORMENT", size: 13, color: UIColor(hex: 0xff8a50), font: Font.bold, kern: 3)
        head.position = CGPoint(x: -pw / 2 + 20, y: cy + ph / 2 - 20)
        head.horizontalAlignmentMode = .left
        head.zPosition = 10
        addChild(head)
        let summary = makeLabel("Heat \(heat)  ·  Soul Shards ×\(String(format: "%.2f", Meta.heatMult(heat)))", size: 14,
                                color: Ink.bone, font: Font.heavy, align: .right)
        summary.position = CGPoint(x: pw / 2 - 20, y: cy + ph / 2 - 20)
        summary.zPosition = 10
        addChild(summary)

        let vows = Vow.allCases
        let top = cy + ph / 2 - 40
        let bottom = B + 56
        let rowH = min(36, (top - bottom) / CGFloat(vows.count))
        let inner = pw - 40
        for (i, v) in vows.enumerated() {
            let y = top - rowH * (CGFloat(i) + 0.5)
            let rank = meta.vowRank(v)
            if i > 0 {
                let sep = SKSpriteNode(color: UIColor(white: 1, alpha: 0.07), size: CGSize(width: inner, height: 1))
                sep.position = CGPoint(x: 0, y: y + rowH / 2)
                sep.zPosition = 9
                addChild(sep)
            }
            let name = makeLabel(v.title, size: min(14, rowH * 0.4), color: rank > 0 ? UIColor(hex: 0xff9a60) : Ink.bone,
                                 font: Font.bold, align: .left)
            name.position = CGPoint(x: -inner / 2, y: y + rowH * 0.16)
            name.zPosition = 10
            addChild(name)
            let eff = makeLabel(v.effect + (v.heatPerRank > 1 ? "  (2 Heat)" : ""), size: min(11.5, rowH * 0.31),
                                color: Ink.boneDark, font: Font.medium, align: .left)
            eff.position = CGPoint(x: -inner / 2, y: y - rowH * 0.2)
            eff.zPosition = 10
            addChild(eff)
            let bw: CGFloat = 34
            for r in 0..<v.maxRank {
                let pip = SKSpriteNode(texture: Tex.gem(r < rank ? 0xff7a2a : 0x3a3030), size: CGSize(width: 10, height: 10))
                pip.position = CGPoint(x: inner / 2 - bw * 2 - 20 - CGFloat(v.maxRank - 1 - r) * 12, y: y)
                pip.zPosition = 10
                addChild(pip)
            }
            let minus = Button("−", size: CGSize(width: bw, height: max(22, rowH - 10)), fontSize: 16) { [weak self] in
                meta.setVow(v, rank - 1)
                self?.build()
            }
            minus.enabled = rank > 0
            minus.position = CGPoint(x: inner / 2 - bw * 1.5 - 6, y: y)
            minus.zPosition = 10
            addChild(minus)
            let plus = Button("+", size: CGSize(width: bw, height: max(22, rowH - 10)), accent: UIColor(hex: 0xff7a2a), fontSize: 16) { [weak self] in
                meta.setVow(v, rank + 1)
                sfx(.roar, 0.3)
                self?.build()
            }
            plus.enabled = rank < v.maxRank
            plus.position = CGPoint(x: inner / 2 - bw / 2, y: y)
            plus.zPosition = 10
            addChild(plus)
        }

        let done = Button("Done", size: CGSize(width: 180, height: 38), accent: Ink.blood, fontSize: 15) { [weak self] in
            self?.showVows = false
            self?.build()
        }
        done.position = CGPoint(x: 0, y: B + 26)
        done.zPosition = 10
        addChild(done)
        let tip = makeLabel("Each point of Heat earns +15% Soul Shards", size: 11, color: Ink.boneDark, font: Font.medium, align: .left)
        tip.position = CGPoint(x: -pw / 2 + 4, y: B + 26)
        tip.zPosition = 10
        if W > 700 { addChild(tip) }
    }

    func startRun(_ saved: RunState?) {
        guard let v = view else { return }
        let weapon = WeaponKind(rawValue: Meta.shared.data.weapon) ?? .blade
        let run = saved ?? RunState(weapon: weapon)
        let g = GameScene(size: size, runData: run)
        sfx(.door)
        v.presentScene(g, transition: .fade(with: .black, duration: 0.8))
    }
}
