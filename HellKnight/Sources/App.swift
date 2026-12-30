import UIKit
import SpriteKit

@main
class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.rootViewController = GameViewController()
        w.makeKeyAndVisible()
        window = w
        return true
    }
}

final class GameViewController: UIViewController {
    private var presented = false
    private let skView = SKView()

    override func loadView() {
        view = UIView(frame: UIScreen.main.bounds)
        view.backgroundColor = .black
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.addSubview(skView)
        skView.frame = view.bounds
        skView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        apply3D()
        skView.isMultipleTouchEnabled = true
        skView.ignoresSiblingOrder = true
        skView.backgroundColor = .clear
        Audio.shared.start()
    }

    /// Puts the 3D view beneath the HUD, or takes it away again. Called at launch and from the title screen.
    func apply3D() {
        if RenderMode.is3D, Stage3D.shared == nil {
            let s = Stage3D(frame: view.bounds)
            view.insertSubview(s.view, belowSubview: skView)
            Stage3D.shared = s
            s.stats.font = .monospacedDigitSystemFont(ofSize: 11, weight: .semibold)
            s.stats.textColor = UIColor(white: 1, alpha: 0.6)
            s.stats.textAlignment = .center
            s.stats.frame = CGRect(x: view.bounds.midX - 140, y: view.bounds.maxY - 24, width: 280, height: 16)
            s.stats.autoresizingMask = [.flexibleLeftMargin, .flexibleRightMargin, .flexibleTopMargin]
            s.view.addSubview(s.stats)
        } else if !RenderMode.is3D, let s = Stage3D.shared {
            s.view.removeFromSuperview()
            Stage3D.shared = nil
        }
        skView.allowsTransparency = Stage3D.shared != nil
        // The game has to step at the same beat the 3D world is drawn, or labels and bodies drift apart by a frame.
        let most = UIScreen.main.maximumFramesPerSecond
        skView.preferredFramesPerSecond = Stage3D.shared == nil ? most : 60
        Stage3D.shared?.onPace = { [weak skView] fps in skView?.preferredFramesPerSecond = fps > 90 ? most : 60 }
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        guard !presented, skView.bounds.width > 0 else { return }
        presented = true
        let scene = ShotMode.initialScene(size: skView.bounds.size) ?? TitleScene(size: skView.bounds.size)
        scene.scaleMode = .resizeFill
        skView.presentScene(scene)
    }

    override func viewSafeAreaInsetsDidChange() {
        super.viewSafeAreaInsetsDidChange()
        if let scene = skView.scene as? BaseScene {
            scene.relayout()
        }
    }

    override var supportedInterfaceOrientations: UIInterfaceOrientationMask { .landscape }
    override var prefersStatusBarHidden: Bool { true }
    override var prefersHomeIndicatorAutoHidden: Bool { true }
    override var preferredScreenEdgesDeferringSystemGestures: UIRectEdge { .all }
}
