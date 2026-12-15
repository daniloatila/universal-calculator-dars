import Foundation
import UIKit
import XCTest

final class ShortScreenTests: XCTestCase {
    @MainActor
    func testPage() throws {
        var observations: [[String: Any]] = []
        var values: [String] = []
        var tipActions: [String] = []
        var frames: [[String: Any]] = []
        var success = false
        func report() {
            let path = FileManager.default.temporaryDirectory.appendingPathComponent("dars-safari-se.png")
            let receipt: [String: Any] = ["observations": observations, "readback": values, "tipActions": tipActions,
                "frames": frames,
                "success": success, "screenshot": path.path]
            if let bytes = try? JSONSerialization.data(withJSONObject: receipt) {
                print("DARS_SAFARI_SE " + String(decoding: bytes, as: UTF8.self))
                try? bytes.write(to: path.deletingPathExtension().appendingPathExtension("json"), options: .atomic)
            }
        }
        report()
        defer {
            report()
            let path = FileManager.default.temporaryDirectory.appendingPathComponent("dars-safari-se.png")
            try? XCUIScreen.main.screenshot().pngRepresentation.write(to: path)
        }
        let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")
        if safari.state != .runningForeground { safari.activate() }
        let view = safari.webViews.firstMatch
        if !view.buttons["Calculate"].waitForExistence(timeout: 15) {
            for label in ["Continue", "Start Browsing", "Get Started", "Not Now"] {
                let prompt = safari.buttons[label].firstMatch
                if prompt.exists && prompt.isHittable { prompt.tap() }
            }
        }
        guard view.waitForExistence(timeout: 30) else { return XCTFail("Safari has no page") }
        // A fresh iOS 26 simulator can put Safari's bookmarks tip above the bottom bar.
        // Only dismiss that specific tip in the disposable simulator, without changing settings.
        let tip = safari.descendants(matching: .any).matching(NSPredicate(
            format: "label CONTAINS[c] %@ OR label CONTAINS[c] %@", "View Bookmarks", "Share Menu, and Open Tabs")).firstMatch
        @MainActor func dismissBookmarksTip() {
            guard tip.exists else { return }
            let close = safari.buttons.matching(NSPredicate(
                format: "label ==[c] %@ OR label ==[c] %@", "Close", "Dismiss")).allElementsBoundByIndex
            if let x = close.first(where: { $0.isHittable && $0.frame.midX > 300 && $0.frame.midY > 350 && $0.frame.midY < 500 }) {
                x.tap()
                tipActions.append("named-close")
            } else if safari.frame.width == 375 && safari.frame.height == 667 && tip.frame.midY > 380 {
                // Center of the close glyph in the captured 375 x 667 simulator frame.
                safari.coordinate(withNormalizedOffset: CGVector(dx: 337.0 / 375.0, dy: 413.0 / 667.0)).tap()
                tipActions.append("identified-tip-close")
            }
            report()
        }
        dismissBookmarksTip()
        let keys = ["6", "Multiply", "7", "Calculate"]
        let expected = ["6", "6*", "6*7"]
        for (index, label) in keys.enumerated() {
            let button = view.buttons.matching(NSPredicate(format: "label == %@ OR identifier == %@", label, label)).firstMatch
            for step in 0...7 {
                let pageFrame = view.frame
                let exists = button.exists
                let tappable = exists && button.isHittable
                let rect: CGRect = exists ? button.frame : .zero
                observations.append(["key": label, "step": step, "exists": exists,
                    "hittable": tappable, "view": String(describing: pageFrame), "button": String(describing: rect)])
                report()
                if tappable || step == 7 { break }
                if index == 0 && step == 1 { dismissBookmarksTip() }
                // Small drags allow correction if a full swipe passes the requested row.
                let down = exists && !rect.isEmpty && rect.midY < pageFrame.midY
                let a = view.coordinate(withNormalizedOffset: CGVector(dx: 0.14, dy: down ? 0.17 : 0.49))
                let b = view.coordinate(withNormalizedOffset: CGVector(dx: 0.14, dy: down ? 0.49 : 0.17))
                a.press(forDuration: 0.08, thenDragTo: b, withVelocity: .slow, thenHoldForDuration: 0.25)
            }
            guard button.exists && button.isHittable else { return XCTFail("\(label) remained out of reach") }
            button.tap()
            if index < expected.count {
                let field = view.textFields.matching(NSPredicate(format: "value == %@", expected[index])).firstMatch
                guard field.waitForExistence(timeout: 20) else { return XCTFail("Missing expression after \(label)") }
                values.append(expected[index])
                report()
            }
        }
        let answer = view.descendants(matching: .any)
            .matching(NSPredicate(format: "value == %@ OR label == %@", "42", "42")).firstMatch
        guard answer.waitForExistence(timeout: 30) else { return XCTFail("Missing accessible result") }
        values.append("42")
        report()
        // Keep the original post-result gesture. Collect pixels separately from the accessibility tree.
        let swipe = !answer.isHittable
        let origin = ProcessInfo.processInfo.systemUptime
        @MainActor func capture(_ name: String) throws {
            let dir = FileManager.default.temporaryDirectory
            let path = dir.appendingPathComponent("dars-" + name + ".png")
            let start = ProcessInfo.processInfo.systemUptime - origin
            try XCUIScreen.main.screenshot().pngRepresentation.write(to: path, options: .atomic)
            let end = ProcessInfo.processInfo.systemUptime - origin
            let present = answer.exists
            let rect: CGRect = present ? answer.frame : .zero
            frames.append(["name": name, "start": start, "end": end, "swipeRequested": swipe,
                           "resultExists": present, "resultFrame": String(describing: rect)])
            report()
        }
        try capture("readback")
        if swipe { view.swipeDown() }
        try capture("first")
        Thread.sleep(forTimeInterval: 4)
        try capture("settled")
        guard answer.exists && view.buttons["Calculate"].exists else {
            return XCTFail("Result or keypad disappeared after reading the answer")
        }
        success = true
    }
}
