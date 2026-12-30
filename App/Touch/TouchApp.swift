#if os(iOS)
import AVFoundation
import UIKit

/// Starts the game on an iPhone or iPad.
final class AppDelegate: UIResponder, UIApplicationDelegate {
    func application(_ application: UIApplication, configurationForConnecting session: UISceneSession, options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let c = UISceneConfiguration(name: nil, sessionRole: session.role)
        c.delegateClass = SceneDelegate.self
        return c
    }
}

final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?
    private var screen: GameController? { window?.rootViewController as? GameController }

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options connection: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene else { return }
        let w = UIWindow(windowScene: scene)
        w.backgroundColor = .black
        w.rootViewController = GameController(options)
        w.makeKeyAndVisible()
        window = w
    }
    func sceneWillResignActive(_ scene: UIScene) { screen?.pause() }
    func sceneDidEnterBackground(_ scene: UIScene) { screen?.sleep(true) }
    func sceneWillEnterForeground(_ scene: UIScene) { screen?.sleep(false) }
}

final class GameController: UIViewController {
    private let options: LaunchOptions
    private var game: TouchView?
    private var isAsleep = false

    init(_ options: LaunchOptions) {
        self.options = options
        super.init(nibName: nil, bundle: nil)
    }
    @available(*, unavailable) required init?(coder: NSCoder) { fatalError() }

    override var prefersStatusBarHidden: Bool { true }
    /// Runes at the lower edge are moved up and down too, so the way home takes two swipes.
    override var preferredScreenEdgesDeferringSystemGestures: UIRectEdge { .bottom }
    /// An iPhone is held upright. An iPad may be held any way.
    override var supportedInterfaceOrientations: UIInterfaceOrientationMask { traitCollection.userInterfaceIdiom == .phone ? .portrait : .all }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black
    }
    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        guard game == nil else { return }
        // the window is there first, so that the system sees the app has started before all the stone is carved
        DispatchQueue.main.async { [self] in
            if options.isErrand {
                let t = Thread { [options] in
                    _ = options.runErrand()
                    exit(0)
                }
                t.stackSize = 8 << 20
                return t.start()
            }
            open()
        }
    }
    private func open() {
        // the game keeps quiet when the phone does, and lets a podcast go on
        try? AVAudioSession.sharedInstance().setCategory(.ambient)
        try? AVAudioSession.sharedInstance().setActive(true)
        do {
            let v = try TouchView(frame: view.bounds, options: options)
            v.autoresizingMask = [.flexibleWidth, .flexibleHeight]
            view.addSubview(v)
            v.layoutIfNeeded()
            v.start()
            v.becomeFirstResponder()
            v.sleep(isAsleep)
            game = v
        } catch {
            let a = UIAlertController(title: "Wonders Reborn cannot start", message: error.localizedDescription, preferredStyle: .alert)
            present(a, animated: false)
        }
    }

    func pause() { game?.pause() }
    func sleep(_ on: Bool) {
        isAsleep = on
        game?.sleep(on)
    }
}
#endif
