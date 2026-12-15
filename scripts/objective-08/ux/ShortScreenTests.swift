import Foundation
import UIKit
import XCTest

final class ShortScreenTests: XCTestCase {
    @MainActor
    func testPage() throws {
        var observations: [[String: Any]] = []
        var values: [String] = []
        var success = false
        func report() {
            let path = FileManager.default.temporaryDirectory.appendingPathComponent("dars-safari-se.png")
            let receipt: [String: Any] = ["observations": observations, "readback": values,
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
                // Small drags allow correction if a full swipe passes the requested row.
                let down = exists && !rect.isEmpty && rect.midY < pageFrame.midY
                let a = view.coordinate(withNormalizedOffset: CGVector(dx: 0.12, dy: down ? 0.33 : 0.72))
                let b = view.coordinate(withNormalizedOffset: CGVector(dx: 0.12, dy: down ? 0.72 : 0.33))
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
        if !answer.isHittable { view.swipeDown() }
        success = true
    }
}
