import AppKit

let options = LaunchOptions(CommandLine.arguments)
let app = NSApplication.shared
if options.framesFolder != nil {
    // draws a list of pictures without opening a window
    FrameWriter(options).run()
    exit(0)
}
if options.bench {
    Bench(options).run()
    exit(0)
}
if options.rehearses {
    Rehearsal(options).run()
    exit(0)
}
if options.recording != nil || options.soundsFolder != nil {
    SoundRecorder(options).run()
    exit(0)
}
let delegate = AppDelegate(options)
app.setActivationPolicy(.regular)
app.delegate = delegate
app.run()
