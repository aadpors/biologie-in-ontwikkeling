"""Unit tests for local browser tab lifecycle tracking."""
import unittest

from examenverwerker.browser_sessions import BrowserSessionRegistry


class BrowserSessionRegistryTests(unittest.TestCase):
    def make_registry(self):
        return BrowserSessionRegistry(heartbeat_timeout=30, shutdown_grace=10, tombstone_lifetime=120)

    def test_default_registry_does_not_shutdown_open_tab_after_long_inactivity(self):
        sessions = BrowserSessionRegistry(shutdown_grace=10, tombstone_lifetime=120)
        sessions.connect("tab-a", now=100)
        # Background browser tabs may throttle heartbeats; elapsed idle time
        # must not be interpreted as the user closing the tab.
        self.assertFalse(sessions.should_shutdown(now=100_000))
        self.assertEqual(sessions.active_count, 1)

    def test_server_does_not_stop_before_any_browser_has_connected(self):
        sessions = self.make_registry()
        self.assertFalse(sessions.should_shutdown(now=100))
        self.assertFalse(sessions.should_shutdown(now=500))

    def test_one_remaining_tab_keeps_server_alive(self):
        sessions = self.make_registry()
        sessions.connect("tab-a", now=100)
        sessions.connect("tab-b", now=100)
        sessions.disconnect("tab-a", now=101)
        sessions.heartbeat("tab-b", now=490)
        self.assertFalse(sessions.should_shutdown(now=500))

    def test_shutdown_waits_for_grace_after_last_tab_closes(self):
        sessions = self.make_registry()
        sessions.connect("tab-a", now=100)
        sessions.disconnect("tab-a", now=101)
        self.assertFalse(sessions.should_shutdown(now=110.9))
        self.assertTrue(sessions.should_shutdown(now=111))

    def test_reload_or_reopen_cancels_pending_shutdown(self):
        sessions = self.make_registry()
        sessions.connect("old-document", now=100)
        sessions.disconnect("old-document", now=101)
        self.assertFalse(sessions.should_shutdown(now=105))
        sessions.connect("new-document", now=106)
        self.assertFalse(sessions.should_shutdown(now=111))

    def test_heartbeat_timeout_catches_an_unannounced_browser_exit(self):
        sessions = self.make_registry()
        sessions.connect("tab-a", now=100)
        sessions.heartbeat("tab-a", now=115)
        self.assertFalse(sessions.should_shutdown(now=144.9))
        self.assertFalse(sessions.should_shutdown(now=145))
        self.assertFalse(sessions.should_shutdown(now=154.9))
        self.assertTrue(sessions.should_shutdown(now=155))

    def test_late_heartbeat_or_connect_cannot_resurrect_closed_tab(self):
        sessions = self.make_registry()
        sessions.connect("tab-a", now=100)
        sessions.disconnect("tab-a", now=101)
        self.assertFalse(sessions.heartbeat("tab-a", now=102))
        self.assertFalse(sessions.connect("tab-a", now=103))
        self.assertEqual(sessions.active_count, 0)

    def test_closing_one_tab_does_not_start_countdown_while_another_remains(self):
        sessions = self.make_registry()
        sessions.connect("tab-a", now=100)
        sessions.connect("tab-b", now=100)
        sessions.disconnect("tab-a", now=101)
        sessions.disconnect("tab-b", now=120)
        self.assertFalse(sessions.should_shutdown(now=129.9))
        self.assertTrue(sessions.should_shutdown(now=130))


if __name__ == "__main__":
    unittest.main()
