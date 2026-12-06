"""Keep the Windows notification area launcher tied to the local server."""

import asyncio
import os
import subprocess

from backend.core.paths import RESOURCE_ROOT
from backend.core.terminal_backends import _sanitized_env
from backend.core.windows_apps import windows_directory


async def _serve_with_tray(server):
    serving = asyncio.create_task(server.serve())
    try:
        while not server.started and not serving.done():
            await asyncio.sleep(0.1)
        if serving.done():
            return await serving
        powershell = windows_directory(system=True) / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
        tray = subprocess.Popen(
            [str(powershell), '-NoLogo', '-NoProfile', '-NonInteractive', '-STA', '-File',
             str(RESOURCE_ROOT / 'scripts' / 'windows_tray.ps1'), str(os.getpid())],
            env=_sanitized_env(), creationflags=subprocess.CREATE_NO_WINDOW,
        )
        while not serving.done() and tray.poll() is None:
            await asyncio.sleep(0.25)
        if tray.poll() not in (None, 0):
            raise RuntimeError('The Private Agent Windows tray could not start or stopped unexpectedly.')
    finally:
        server.should_exit = True
        await serving


def serve_desktop(server, registry):
    if os.name != 'nt':
        raise SystemExit('Windows desktop mode requires Windows.')
    registry.windows_desktop_enabled = True
    try:
        asyncio.run(_serve_with_tray(server))
    finally:
        registry.windows_desktop_enabled = False
