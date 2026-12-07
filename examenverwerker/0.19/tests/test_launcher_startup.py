"""Tests for readiness-aware startup and browser-driven shutdown."""
import asyncio
import unittest
from unittest.mock import patch

from examenverwerker.browser_sessions import BrowserSessionRegistry
from examenverwerker.launcher import serve_until_ready


class FakeServer:
    def __init__(self, *, startup_delay=0.01):
        self.started = False
        self.should_exit = False
        self.startup_delay = startup_delay

    async def serve(self):
        await asyncio.sleep(self.startup_delay)
        if self.should_exit:
            return
        self.started = True
        while not self.should_exit:
            await asyncio.sleep(0.001)


class LauncherStartupTests(unittest.IsolatedAsyncioTestCase):
    async def test_browser_opens_only_after_server_started(self):
        server = FakeServer()

        def open_browser(_url):
            self.assertTrue(server.started)
            server.should_exit = True
            return True

        with patch("examenverwerker.launcher.webbrowser.open", side_effect=open_browser) as opener:
            await serve_until_ready(
                server, "http://127.0.0.1:8000/", open_browser=True,
                startup_timeout=1, poll_interval=0.001,
                session_registry=BrowserSessionRegistry(shutdown_grace=0.01),
                shutdown_check_interval=0.001,
            )
        opener.assert_called_once_with("http://127.0.0.1:8000/")

    async def test_last_browser_tab_closure_stops_server_without_ctrl_c(self):
        server = FakeServer()
        sessions = BrowserSessionRegistry(heartbeat_timeout=1, shutdown_grace=0.01)

        def open_browser(_url):
            sessions.connect("tab-one")

            async def close_tab():
                await asyncio.sleep(0.01)
                sessions.disconnect("tab-one")

            asyncio.create_task(close_tab())
            return True

        with patch("examenverwerker.launcher.webbrowser.open", side_effect=open_browser):
            await serve_until_ready(
                server, "http://127.0.0.1:8000/", open_browser=True,
                startup_timeout=1, poll_interval=0.001,
                session_registry=sessions, shutdown_check_interval=0.001,
            )
        self.assertTrue(server.should_exit)
        self.assertEqual(sessions.active_count, 0)

    async def test_startup_error_does_not_open_browser(self):
        server = FakeServer()

        async def stop_early():
            await asyncio.sleep(0)
            return

        server.serve = stop_early
        with patch("examenverwerker.launcher.webbrowser.open") as opener:
            with self.assertRaises(RuntimeError):
                await serve_until_ready(
                    server, "http://127.0.0.1:8000/", open_browser=True,
                    startup_timeout=1, poll_interval=0.001,
                )
        opener.assert_not_called()

    async def test_startup_timeout_does_not_open_browser(self):
        server = FakeServer(startup_delay=10)
        with patch("examenverwerker.launcher.webbrowser.open") as opener:
            with self.assertRaises(TimeoutError):
                await serve_until_ready(
                    server, "http://127.0.0.1:8000/", open_browser=True,
                    startup_timeout=0.01, poll_interval=0.001,
                )
        self.assertFalse(server.started)
        opener.assert_not_called()


if __name__ == "__main__":
    unittest.main()
