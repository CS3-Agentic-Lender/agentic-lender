import XCTest

/// A borrower whose first application is submitted after the tabs opened: the broker's message shows
/// the badge on Messages without opening Messages or signing in again, and reading it clears the badge.
final class MessagesBadgeUITests: EndToEndTestCase {
    func testTheBrokersFirstMessageShowsTheBadgeUntilItIsRead() async throws {
        try signIn()
        let messagesTab = app.tabBars.buttons["Messages"]
        XCTAssertTrue(messagesTab.waitForExistence(timeout: Self.timeout))
        XCTAssertTrue(waitForBadge(nil, on: messagesTab), "no badge before there is an application")

        let applicationID = try await testBorrower.seedSubmittedApplication()
        try await testBorrower.seedBrokerMessage("Welcome! I'll look at this today.", on: applicationID)

        XCTAssertTrue(waitForBadge("1", on: messagesTab), "the badge reads \(String(describing: messagesTab.value))")

        messagesTab.tap()
        waitFor("messages.thread")
        app.tabBars.buttons["Home"].tap()
        XCTAssertTrue(waitForBadge(nil, on: messagesTab), "the badge clears once the message is read")
    }

    /// The tab's badge is in its accessibility value ("1 item"), which is empty when there is no badge.
    private func waitForBadge(_ count: String?, on tab: XCUIElement) -> Bool {
        let deadline = Date().addingTimeInterval(Self.timeout)
        while Date() < deadline {
            let value = (tab.value as? String) ?? ""
            if count.map({ value.hasPrefix($0) }) ?? value.isEmpty { return true }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        }
        return false
    }
}
