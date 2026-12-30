#if os(macOS)
import AppKit

let options = LaunchOptions(CommandLine.arguments)
let app = NSApplication.shared
if options.isErrand { app.setActivationPolicy(.prohibited) }  // what needs no window needs no icon in the Dock either
if options.runErrand() { exit(0) }
let delegate = AppDelegate(options)
app.setActivationPolicy(.regular)
app.delegate = delegate
app.run()
#else
import UIKit

let options = LaunchOptions(CommandLine.arguments)
UIApplicationMain(CommandLine.argc, CommandLine.unsafeArgv, nil, NSStringFromClass(AppDelegate.self))
#endif
