"""Security hardening: headers, cookie flags, admin-only access, login rate limiting."""
import os
import time
from functools import wraps
from collections import defaultdict, deque
from flask import abort, request, current_app
from flask_login import current_user

CSP = ("default-src 'self'; "
       "script-src 'self' https://cdn.jsdelivr.net; "
       "style-src 'self' https://cdn.jsdelivr.net https://fonts.googleapis.com 'unsafe-inline'; "
       "font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; "
       "frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'")

def init_security(app):
    prod = not app.debug and not app.testing
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=prod,
        REMEMBER_COOKIE_HTTPONLY=True, REMEMBER_COOKIE_SECURE=prod, REMEMBER_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=60 * 60 * 8, MAX_CONTENT_LENGTH=1 * 1024 * 1024,
        WTF_CSRF_TIME_LIMIT=60 * 60)

    @app.after_request
    def headers(resp):
        resp.headers.setdefault("Content-Security-Policy", CSP)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if request.is_secure:
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if request.path.startswith(("/dashboard", "/add_", "/login")):
            resp.headers["Cache-Control"] = "no-store"
        return resp

def admin_required(view):
    """Only the site owner may use admin pages: the ADMIN_USERNAME account when set."""
    @wraps(view)
    def wrapped(*a, **kw):
        if not current_user.is_authenticated:
            return current_app.login_manager.unauthorized()
        owner = os.environ.get('ADMIN_USERNAME', '').strip()
        if owner and current_user.username != owner:
            abort(403)
        return view(*a, **kw)
    return wrapped

class RateLimiter:
    """In-memory sliding window per client IP (fine for one small instance)."""
    def __init__(self, limit, window):
        self.limit, self.window, self.hits = limit, window, defaultdict(deque)
    def blocked(self, key):
        q, now = self.hits[key], time.time()
        while q and q[0] < now - self.window: q.popleft()
        return len(q) >= self.limit
    def hit(self, key): self.hits[key].append(time.time())
    def reset(self, key): self.hits.pop(key, None)

login_limiter = RateLimiter(limit=5, window=15 * 60)      # 5 failed logins / 15 min
contact_limiter = RateLimiter(limit=3, window=10 * 60)    # 3 messages / 10 min

def client_ip():
    return request.remote_addr or "unknown"  # ProxyFix sets this from X-Forwarded-For on Render
