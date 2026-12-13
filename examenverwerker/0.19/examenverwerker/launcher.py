"""Launch Uvicorn, open the browser when ready, and stop after the last tab."""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
import time
import webbrowser
from typing import Any

from .browser_sessions import browser_sessions


async def _stop_when_tabs_close(server: Any, registry: Any, check_interval: float) -> None:
    while not server.should_exit:
        if registry.should_shutdown():
            print(
                "INFO: Alle Examenverwerker-tabbladen zijn gesloten; "
                "de server wordt automatisch afgesloten.",
                flush=True,
            )
            server.should_exit = True
            return
        await asyncio.sleep(check_interval)


async def serve_until_ready(
    server: Any,
    url: str,
    *,
    open_browser: bool,
    startup_timeout: float = 600.0,
    poll_interval: float = 0.1,
    session_registry: Any = browser_sessions,
    shutdown_check_interval: float = 0.5,
) -> None:
    """Open the browser only after Uvicorn reports full application readiness."""
    if startup_timeout <= 0:
        raise ValueError("startup_timeout must be positive")
    if poll_interval <= 0 or shutdown_check_interval <= 0:
        raise ValueError("poll intervals must be positive")

    server_task = asyncio.create_task(server.serve())
    monitor_task = None
    deadline = time.monotonic() + startup_timeout

    try:
        while not server.started:
            if server_task.done():
                await server_task
                raise RuntimeError("Uvicorn stopped before the application became ready.")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(
                    f"The application did not become ready within {startup_timeout:g} seconds."
                )
            await asyncio.sleep(min(poll_interval, remaining))

        # Wait for the first browser registration before starting the idle timer.
        monitor_task = asyncio.create_task(
            _stop_when_tabs_close(server, session_registry, shutdown_check_interval)
        )

        if open_browser:
            print("INFO: Server is gereed; de webpagina wordt geopend.", flush=True)
            try:
                opened = webbrowser.open(url)
                if not opened:
                    print(
                        f"WAARSCHUWING: Open de webpagina handmatig: {url}",
                        file=sys.stderr,
                        flush=True,
                    )
            except Exception as exc:
                print(
                    f"WAARSCHUWING: Browser openen mislukte ({exc}). Open handmatig: {url}",
                    file=sys.stderr,
                    flush=True,
                )
        else:
            print("INFO: Browser automatisch openen overgeslagen.", flush=True)

        # Uvicorn stays attached to the console. Ctrl+C remains an emergency stop.
        await server_task
    except BaseException:
        if not server_task.done():
            server.should_exit = True
            server_task.cancel()
            await asyncio.gather(server_task, return_exceptions=True)
        raise
    finally:
        if monitor_task and not monitor_task.done():
            monitor_task.cancel()
            await asyncio.gather(monitor_task, return_exceptions=True)


def _browser_enabled() -> bool:
    value = os.environ.get("EXAMENVERWERKER_NO_BROWSER", "").strip().casefold()
    return value not in {"1", "true", "yes", "on"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Start de Examenverwerker en beheer de lokale browsersessies."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--startup-timeout", type=float, default=600.0)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port moet tussen 1 en 65535 liggen.")

    import uvicorn

    url = f"http://{args.host}:{args.port}/"
    server = uvicorn.Server(uvicorn.Config(
        "examenverwerker.main:app",
        host=args.host,
        port=args.port,
        log_level="info",
    ))
    try:
        asyncio.run(serve_until_ready(
            server,
            url,
            open_browser=_browser_enabled(),
            startup_timeout=args.startup_timeout,
        ))
    except KeyboardInterrupt:
        return 130
    except TimeoutError as exc:
        print(f"FOUT: {exc}", file=sys.stderr, flush=True)
        print(
            "De server is niet gereed gekomen. Controleer de Uvicorn-meldingen hierboven.",
            file=sys.stderr,
            flush=True,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
