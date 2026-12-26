// © 2026 crypthoda. All rights reserved.
import ScreenCaptureKit
import AVFoundation
import AppKit
@available(macOS 15.0, *)
final class Recorder: NSObject, SCRecordingOutputDelegate {
    var finished = false
    func recordingOutputDidFinishRecording(_ recordingOutput: SCRecordingOutput) { finished = true }
    func recordingOutput(_ recordingOutput: SCRecordingOutput, didFailWithError error: any Error) { print(error); exit(2) }
}
@main struct Capture {
    static func main() async throws {
        _ = NSApplication.shared
        let content = try await SCShareableContent.excludingDesktopWindows(true, onScreenWindowsOnly: false)
        for w in content.windows where w.owningApplication?.bundleIdentifier == "es.fxgam.steamac" {print(w.windowID, w.frame, w.isOnScreen, w.windowLayer, w.title ?? "")}
        guard let win = content.windows.filter({$0.title?.contains("FX Steam Launcher") == true}).filter({$0.owningApplication?.bundleIdentifier == "es.fxgam.steamac" || $0.owningApplication?.applicationName == "FX Steam Launcher"}).max(by: {$0.frame.height < $1.frame.height}) else {print("FX window unavailable");return}
        print(win.frame,win.isOnScreen); fflush(stdout)
        let config = SCStreamConfiguration()
        config.width = 1440
        config.height = Int(720 * win.frame.height / win.frame.width) * 2
        config.minimumFrameInterval = CMTime(value:1,timescale:30)
        config.showsCursor = false
        let stream = SCStream(filter:SCContentFilter(desktopIndependentWindow:win), configuration:config, delegate:nil)
        let options = SCRecordingOutputConfiguration()
        options.outputFileType = .mov; options.outputURL = URL(fileURLWithPath:CommandLine.arguments[1])
        let delegate = Recorder()
        let output = SCRecordingOutput(configuration:options, delegate:delegate)
        try stream.addRecordingOutput(output)
        try await stream.startCapture()
        try await Task.sleep(for:.seconds(Int(CommandLine.arguments[2])!))
        try await stream.stopCapture()
        for _ in 0..<50 { if delegate.finished { break }; try await Task.sleep(for:.milliseconds(100)) }
    }
}
