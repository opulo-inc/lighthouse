# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Simple helper for cases where the host is unable to start or unexpectedly crashes. It's a simple web app that shows
the current status of the host service and provides options to view logs, restart the service, or reboot the machine.
"""

import asyncio
import os

from aiohttp import web


async def _proc(cmd):
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    stdout, _ = await proc.communicate()
    return stdout.decode("utf-8")


async def get_host_status():
    return await _proc("systemctl --user status --no-pager --output cat --lines 40 host.service")


async def get_host_logs():
    return await _proc("journalctl --user-unit host.service --output cat --invocation=0 --no-pager")


async def restart_host():
    return await _proc("systemctl --user restart host.service")


async def reboot_host():
    return await _proc("sudo systemctl reboot --when +30s")


async def _handle_root(req: web.Request) -> web.Response:
    raise web.HTTPFound(location="/rescue")


async def _handle_rescue(req: web.Request) -> web.Response:
    status = await get_host_status()
    return web.Response(
        text=f"""
<!doctype html>
<html>
<body>
    <div style="display: flex; flex-direction: row; gap: 1em; justify-content: start; margin-bottom: 1em; align-items: baseline;">
        <a href="/rescue">Refresh Status</a>
        <a href="/rescue/logs">View Full Logs</a>
        <form method="post" action="/rescue/restart">
            <button type="submit">Restart Host Service</button>
        </form>
        <form method="post" action="/rescue/reboot">
            <button type="submit">Reboot Host Machine</button>
        </form>
    </div>
    <pre>{status}</pre>
</body>
</html>
""",
        content_type="text/html",
    )


async def _handle_host_logs(req: web.Request) -> web.Response:
    logs = await get_host_logs()
    return web.Response(text=logs, content_type="text/plain")


async def _handle_reboot(req: web.Request) -> web.Response:
    await reboot_host()
    raise web.HTTPFound(location="/rescue")


async def _handle_restart_host(req: web.Request) -> web.Response:
    await restart_host()
    raise web.HTTPFound(location="/rescue")


def main():
    app = web.Application()
    app.add_routes(
        [
            web.get("/", _handle_root),
            web.get("/rescue", _handle_rescue),
            web.get("/rescue/logs", _handle_host_logs),
            web.post("/rescue/restart", _handle_restart_host),
            web.post("/rescue/reboot", _handle_reboot),
        ]
    )

    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "4001"))

    web.run_app(app, host=host, port=port)


if __name__ == "__main__":
    main()
