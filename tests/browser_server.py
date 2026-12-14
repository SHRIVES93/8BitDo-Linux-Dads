"""Serve the real browser transport in an isolated home for browser CI.

This is a test executable, never an installed entry point. Hardware mutations
are refused before the backend. Controller labels may be edited only inside
the temporary home, so browser tests can exercise real durable operation flows.
"""
import argparse
import os
from pathlib import Path
import signal
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4174)
    args = parser.parse_args()
    token = os.environ.get("BUTTON_BUDDY_TEST_TOKEN")
    if not token or len(token) < 32:
        parser.error("Set a disposable BUTTON_BUDDY_TEST_TOKEN with at least 32 characters.")
    if not 1024 <= args.port <= 65535:
        parser.error("Use an unprivileged test port.")
    with tempfile.TemporaryDirectory(prefix="button-buddy-browser-test-") as temporary:
        home = Path(temporary)
        for name in ("config", "state", "data", "runtime"):
            (home / name).mkdir(mode=0o700)
        os.environ.update({"HOME": str(home), "XDG_CONFIG_HOME": str(home / "config"),
                           "XDG_STATE_HOME": str(home / "state"), "XDG_DATA_HOME": str(home / "data"),
                           "XDG_RUNTIME_DIR": str(home / "runtime")})
        sys.path.insert(0, str(ROOT / "src"))
        from button_buddy import browser_api, web_service
        runner = web_service.APIRunner()
        label_actions = {"profile_save", "profile_delete", "profile_steam_player"}

        def backend(request, mutation=False):
            if mutation and request["action"] not in label_actions:
                return {"api_version": 1, "ok": False, "error": {
                    "code": "fixture_read_only", "message": "Browser CI does not change host hardware or services."}}
            return runner(request, mutation=mutation)

        app = web_service.Application(runner=backend, read_actions=browser_api.READ_ACTIONS,
                                      mutation_actions=browser_api.MUTATION_ACTIONS,
                                      bookkeeping_actions=browser_api.BOOKKEEPING_ACTIONS, token=token,
                                      build="browser-ci", current=lambda: True)
        server = web_service._http_server(app, port=args.port)
        app.port = int(server.effective_port)
        for signum in (signal.SIGTERM, signal.SIGINT):
            signal.signal(signum, lambda _signum, _frame: app.request_stop())
        print(f"Browser test service ready on 127.0.0.1:{app.port}", flush=True)
        try:
            while not app.stop_requested.is_set():
                server.asyncore.loop(timeout=0.2, map=server._map, count=1, use_poll=True)
            until = time.monotonic() + 0.3
            while time.monotonic() < until:
                server.asyncore.loop(timeout=0.05, map=server._map, count=1, use_poll=True)
        finally:
            app.close()
            runner.close()
            server.task_dispatcher.shutdown(cancel_pending=True, timeout=3)
            server.asyncore.close_all(server._map)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
