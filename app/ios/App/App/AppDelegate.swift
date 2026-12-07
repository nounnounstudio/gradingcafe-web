import UIKit
import Capacitor
import UnityAds

@UIApplicationMain
class AppDelegate: UIResponder, UIApplicationDelegate {

    var window: UIWindow?

    func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        // Override point for customization after application launch.
        return true
    }

    func applicationWillResignActive(_ application: UIApplication) {
        // Sent when the application is about to move from active to inactive state. This can occur for certain types of temporary interruptions (such as an incoming phone call or SMS message) or when the user quits the application and it begins the transition to the background state.
        // Use this method to pause ongoing tasks, disable timers, and invalidate graphics rendering callbacks. Games should use this method to pause the game.
    }

    func applicationDidEnterBackground(_ application: UIApplication) {
        // Use this method to release shared resources, save user data, invalidate timers, and store enough application state information to restore your application to its current state in case it is terminated later.
        // If your application supports background execution, this method is called instead of applicationWillTerminate: when the user quits.
    }

    func applicationWillEnterForeground(_ application: UIApplication) {
        // Called as part of the transition from the background to the active state; here you can undo many of the changes made on entering the background.
    }

    func applicationDidBecomeActive(_ application: UIApplication) {
        // Restart any tasks that were paused (or not yet started) while the application was inactive. If the application was previously in the background, optionally refresh the user interface.
    }

    func applicationWillTerminate(_ application: UIApplication) {
        // Called when the application is about to terminate. Save data if appropriate. See also applicationDidEnterBackground:.
    }

    func application(_ application: UIApplication,
                     configurationForConnecting connectingSceneSession: UISceneSession,
                     options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let config = UISceneConfiguration(name: "Default Configuration",
                                          sessionRole: connectingSceneSession.role)
        config.delegateClass = SceneDelegate.self
        return config
    }
}

// Bruecke Spiel -> Unity Ads (ab 1.1.1, Build 5). Unity ist der Ersatz, wenn AdMob keine Anzeige liefert.
// Plugin-Name im Spiel: "KKUnityAds" (setup, load, show).

// Nimmt die Rueckmeldungen von Unity entgegen. Die Methoden heissen fuer Objective-C genau so,
// wie Unity sie aufruft (UnityAdsInitializationDelegate, UnityAdsLoadDelegate, UnityAdsShowDelegate).
final class KKUnityRelay: NSObject {
    // state: 1 = fertig/ganz gesehen, 0 = uebersprungen, -1 = Fehler
    var done: ((Int, String?) -> Void)?

    private func fire(_ state: Int, _ message: String?) {
        let cb = done
        done = nil
        cb?(state, message)
    }

    @objc(initializationComplete)
    func initOk() { fire(1, nil) }

    @objc(initializationFailed:withMessage:)
    func initFailed(_ error: Int, message: String) { fire(-1, message) }

    @objc(unityAdsAdLoaded:)
    func adLoaded(_ placementId: String) { fire(1, nil) }

    @objc(unityAdsAdFailedToLoad:withError:withMessage:)
    func adFailedToLoad(_ placementId: String, error: Int, message: String) { fire(-1, message) }

    @objc(unityAdsShowComplete:withFinishState:)
    func showComplete(_ placementId: String, state: Int) {
        // kUnityShowCompletionStateSkipped = 0, kUnityShowCompletionStateCompleted = 1
        fire(state == 1 ? 1 : 0, nil)
    }

    @objc(unityAdsShowFailed:withError:withMessage:)
    func showFailed(_ placementId: String, error: Int, message: String) { fire(-1, message) }

    @objc(unityAdsShowStart:)
    func showStart(_ placementId: String) {}

    @objc(unityAdsShowClick:)
    func showClick(_ placementId: String) {}
}

@objc(KKUnityAdsPlugin)
public class KKUnityAdsPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "KKUnityAdsPlugin"
    public let jsName = "KKUnityAds"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "setup", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "load", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "show", returnType: CAPPluginReturnPromise)
    ]

    // Haelt die Empfaenger fest, bis Unity geantwortet hat.
    private var relays: [KKUnityRelay] = []

    private func makeRelay(_ done: @escaping (Int, String?) -> Void) -> KKUnityRelay {
        let relay = KKUnityRelay()
        relay.done = { [weak self, weak relay] state, message in
            done(state, message)
            DispatchQueue.main.async {
                if let r = relay { self?.relays.removeAll { $0 === r } }
            }
        }
        relays.append(relay)
        return relay
    }

    @objc func setup(_ call: CAPPluginCall) {
        guard let gameId = call.getString("gameId"), !gameId.isEmpty else {
            call.reject("setup: gameId fehlt")
            return
        }
        // TestFlight-Builds (und Apples Pruefer) bekommen automatisch Testanzeigen,
        // die Version aus dem App Store echte Anzeigen.
        let isTestFlight = Bundle.main.appStoreReceiptURL?.lastPathComponent == "sandboxReceipt"
        let testMode = call.getBool("testMode", false) || isTestFlight
        DispatchQueue.main.async {
            if UnityAds.isInitialized() {
                call.resolve()
                return
            }
            let relay = self.makeRelay { state, message in
                if state == 1 { call.resolve() } else { call.reject(message ?? "Unity Ads: Start fehlgeschlagen") }
            }
            UnityAds.initialize(gameId, testMode: testMode,
                                initializationDelegate: unsafeBitCast(relay, to: UnityAdsInitializationDelegate.self))
        }
    }

    @objc func load(_ call: CAPPluginCall) {
        guard let placementId = call.getString("placementId"), !placementId.isEmpty else {
            call.reject("load: placementId fehlt")
            return
        }
        DispatchQueue.main.async {
            let relay = self.makeRelay { state, message in
                if state == 1 { call.resolve() } else { call.reject(message ?? "Unity Ads: keine Anzeige") }
            }
            UnityAds.load(placementId, loadDelegate: unsafeBitCast(relay, to: UnityAdsLoadDelegate.self))
        }
    }

    @objc func show(_ call: CAPPluginCall) {
        guard let placementId = call.getString("placementId"), !placementId.isEmpty else {
            call.reject("show: placementId fehlt")
            return
        }
        DispatchQueue.main.async {
            guard let vc = self.bridge?.viewController else {
                call.reject("show: kein Bildschirm")
                return
            }
            let relay = self.makeRelay { state, message in
                if state < 0 { call.reject(message ?? "Unity Ads: Anzeige fehlgeschlagen") } else { call.resolve(["completed": state == 1]) }
            }
            UnityAds.show(vc, placementId: placementId, showDelegate: unsafeBitCast(relay, to: UnityAdsShowDelegate.self))
        }
    }
}

// Meldet das Unity-Ads-Plugin bei Capacitor an (im Storyboard als Start-Bildschirm eingetragen).
class NounViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(KKUnityAdsPlugin())
    }
}
