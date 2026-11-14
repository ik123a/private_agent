"""Inert trusted-asset app for a future cookie-free loopback preview listener.

Not registered with the main app. Source, sessions and private APIs are forbidden.
"""
import hashlib
import ipaddress
import re
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import Response

ASSET_TYPES = {'renderer.html': 'text/html', 'renderer.js': 'text/javascript',
               'worker.js': 'text/javascript'}
MAX_ASSET_BYTES = 4 * 1024 * 1024


def build_preview_app(*, assets, hashes, authority, parent_origin):
    parent = urlsplit(parent_origin)
    try:
        valid_parent = (parent.scheme == 'http' and parent.hostname in {'127.0.0.1', 'localhost', '::1'}
                        and parent.port and not parent.username and not parent.password
                        and not parent.path and not parent.query and not parent.fragment
                        and parent_origin == 'http://' + parent.netloc)
        match = re.fullmatch(r'127\.0\.0\.2:([1-9][0-9]{0,4})', authority)
        valid_authority = match and int(match.group(1)) <= 65535
    except (ValueError, TypeError):
        valid_parent = valid_authority = False
    if not valid_parent or not valid_authority:
        raise ValueError('Invalid preview origin configuration.')
    if set(assets) != set(ASSET_TYPES) or set(hashes) != set(assets):
        raise ValueError('Invalid preview asset manifest.')
    frozen = {}
    for name, (body, mime) in assets.items():
        if (not isinstance(body, bytes) or mime != ASSET_TYPES[name]
                or hashlib.sha256(body).hexdigest() != hashes[name]):
            raise ValueError('Preview asset integrity check failed.')
        frozen[name] = (body, mime)
    if sum(len(body) for body, _ in frozen.values()) > MAX_ASSET_BYTES:
        raise ValueError('Preview asset budget exceeded.')
    origin = 'http://' + authority
    csp = ("default-src 'none'; script-src " + origin + '/renderer.js ' +
           "'wasm-unsafe-eval'; style-src 'unsafe-inline'; worker-src blob:; " +
           'connect-src ' + origin + "/worker.js; img-src data:; font-src 'none'; " +
           "media-src 'none'; frame-src 'none'; object-src 'none'; base-uri 'none'; " +
           "form-action 'none'; frame-ancestors " + parent_origin)
    headers = {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
               'Referrer-Policy': 'no-referrer', 'X-DNS-Prefetch-Control': 'off',
               'Access-Control-Allow-Origin': '*', 'Content-Security-Policy': csp,
               'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), clipboard-read=(), '
                                     'clipboard-write=(), fullscreen=(), payment=(), usb=(), serial=()'}
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)

    @app.middleware('http')
    async def boundary(request: Request, call_next):
        try:
            local = bool(request.client) and ipaddress.ip_address(request.client.host).is_loopback
        except ValueError:
            local = False
        if (not local or request.headers.get('host') != authority
                or 'cookie' in request.headers or 'authorization' in request.headers):
            return Response(status_code=403, headers=headers)
        response = await call_next(request)
        response.headers.update(headers)
        return response

    @app.get('/{name}')
    def asset(name: str):
        if name not in frozen:
            return Response(status_code=404)
        body, mime = frozen[name]
        return Response(body, media_type=mime)

    return app
