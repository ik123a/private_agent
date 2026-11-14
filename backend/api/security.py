"""Same-origin local sessions; callers cannot choose trusted origins at runtime."""
import hmac
import os
import secrets
import ipaddress
from urllib.parse import urlsplit
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class LocalSecurityMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, allowed_hosts=None, token=None):
        super().__init__(app)
        self.allowed_hosts = allowed_hosts or {'localhost', '127.0.0.1', '[::1]'}
        self.token = token if token is not None else os.getenv('PRIVATE_AGENT_API_TOKEN', '')
        self.session = secrets.token_urlsafe(48)

    async def dispatch(self, request, call_next):
        host = request.headers.get('host', '')
        try:
            hostname = urlsplit('http://' + host).hostname or ''
        except ValueError:
            return JSONResponse({'detail': 'Invalid host.'}, status_code=403)
        if hostname not in self.allowed_hosts and '[' + hostname + ']' not in self.allowed_hosts:
            return JSONResponse({'detail': 'Untrusted host.'}, status_code=403)
        origin = request.headers.get('origin')
        expected = request.url.scheme + '://' + host
        if origin and origin != expected:
            return JSONResponse({'detail': 'Cross-origin request denied.'}, status_code=403)
        if request.headers.get('sec-fetch-site') == 'cross-site':
            return JSONResponse({'detail': 'Cross-site request denied.'}, status_code=403)
        supplied = request.headers.get('authorization', '')
        bearer_ok = bool(self.token) and hmac.compare_digest(supplied, 'Bearer ' + self.token)
        cookie_ok = hmac.compare_digest(request.cookies.get('private_agent_session', ''), self.session)
        try:
            local_peer = bool(request.client) and ipaddress.ip_address(request.client.host).is_loopback
        except ValueError:
            local_peer = False
        if not local_peer and not bearer_ok:
            return JSONResponse({'detail': 'Remote clients require a configured API token.'}, status_code=403)
        if request.url.path == '/api/session' and request.method == 'POST':
            if self.token and not bearer_ok and not cookie_ok:
                return JSONResponse({'detail': 'API token required.'}, status_code=401)
            response = JSONResponse({'authenticated': True})
            response.set_cookie('private_agent_session', self.session, httponly=True,
                                secure=request.url.scheme == 'https', samesite='strict', path='/')
            return response
        protected = request.url.path.startswith(('/api/', '/webhook/', '/media', '/docs', '/openapi'))
        if protected and not bearer_ok and not cookie_ok:
            return JSONResponse({'detail': 'Authentication required.'}, status_code=401)
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
            "font-src 'self'; connect-src 'self'; media-src 'self' blob:; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        # Preview origins come only from integrity-checked loopback listeners.
        from backend.core.preview_sessions import preview_manager
        if request.url.path in {'/','/index.html'} and all(os.getenv(name,'false').lower()=='true' for name in ('PRIVATE_AGENT_ARTIFACTS_ENABLED','PRIVATE_AGENT_PREVIEWS_ENABLED')):
            try:preview_manager.ensure_origin(expected)
            except (ValueError,OSError):pass
        origins=preview_manager.origins
        if origins:
            response.headers['Content-Security-Policy']+='; frame-src '+' '.join(origins)
        return response
