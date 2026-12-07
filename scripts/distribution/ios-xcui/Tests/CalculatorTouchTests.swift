import Foundation
import XCTest

final class CalculatorTouchTests: XCTestCase {
    @MainActor
    private func exercise(_ app: XCUIApplication, surface: String) throws {
        continueAfterFailure = false
        if app.state != .runningForeground {
            if surface == "native" {
                app.launch()
            } else {
                app.activate()
            }
        }
        let view = app.webViews.firstMatch
        if surface == "safari" && !view.buttons["6"].waitForExistence(timeout: 5) {
            for label in ["Continue", "Start Browsing", "Get Started", "Not Now"] {
                let prompt = app.buttons[label].firstMatch
                if prompt.exists && prompt.isHittable { prompt.tap() }
            }
        }
        let digits = ["6", "Multiply", "7", "Calculate"]
        let expected = ["6", "6*", "6*7"]
        let fields = view.textFields
        var readback: [String] = []
        XCTAssertTrue(view.waitForExistence(timeout: 30), "No calculator WebView in \(surface)")
        for (index, label) in digits.enumerated() {
            let button = view.buttons.matching(NSPredicate(format: "label == %@ OR identifier == %@", label, label)).firstMatch
            for _ in 0..<4 {
                if button.exists && button.isHittable { break }
                view.swipeUp()
            }
            XCTAssertTrue(button.exists && button.isHittable, "\(label) is not tappable in \(surface)")
            button.tap()
            if index < expected.count {
                let value = expected[index]
                let field = fields.matching(NSPredicate(format: "value == %@", value)).firstMatch
                XCTAssertTrue(field.waitForExistence(timeout: 12), "\(surface) did not expose expression \(value)")
                readback.append(value)
            }
        }
        let answer = view.descendants(matching: .any)
            .matching(NSPredicate(format: "value == %@ OR label == %@", "42", "42")).firstMatch
        XCTAssertTrue(answer.waitForExistence(timeout: 25), "\(surface) did not expose the result 42")
        for _ in 0..<3 {
            if answer.isHittable { break }
            view.swipeDown()
        }
        let frame = FileManager.default.temporaryDirectory.appendingPathComponent("dars-\(surface)-touch.png")
        try XCUIScreen.main.screenshot().pngRepresentation.write(to: frame)
        let receipt: [String: Any] = ["surface": surface, "keys": digits, "keypad_readback": readback,
                                     "accessibility_result": "42", "screenshot_path": frame.path]
        let encoded = try JSONSerialization.data(withJSONObject: receipt)
        print("DARS_XCUI_RESULT " + String(decoding: encoded, as: UTF8.self))
    }

    @MainActor
    func testNativeKeypad() throws {
        try exercise(XCUIApplication(bundleIdentifier: "io.github.daniloatila.dars"), surface: "native")
    }

    @MainActor
    func testSafariKeypad() throws {
        try exercise(XCUIApplication(bundleIdentifier: "com.apple.mobilesafari"), surface: "safari")
    }
}
