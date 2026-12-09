"""Password gate for API settings; canvas usage remains public on the LAN."""
import asyncio
import hashlib
import hmac
import json
import posixpath
import secrets
import threading
import time
from urllib.parse import unquote, urlsplit

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse

COOKIE = 'canvas_settings_session'
SESSION_SECONDS = 8 * 60 * 60


def install_settings_auth(app, config_path, login_page):
    config = json.loads(config_path.read_text(encoding='utf-8'))
    salt = bytes.fromhex(config['salt'])
    expected = bytes.fromhex(config['password_hash'])
    iterations = int(config['iterations'])
    sessions, failures = {}, {}
    lock = threading.Lock()

    def session_key(request):
        token = request.cookies.get(COOKIE, '')
        return hashlib.sha256(token.encode()).hexdigest() if token else ''

    def authenticated(request):
        now = time.time()
        with lock:
            for key in list(sessions):
                if sessions[key] <= now:
                    del sessions[key]
            return sessions.get(session_key(request), 0) > now

    def same_origin(request):
        origin = request.headers.get('origin')
        return not origin or (urlsplit(origin).scheme == request.url.scheme and urlsplit(origin).netloc == request.url.netloc)

    def path_of(request):
        return posixpath.normpath(unquote(request.url.path).replace('\\', '/'))

    def protected(path, method):
        if path == '/api/config/token':
            return True
        if path.startswith('/api/providers'):
            return method not in {'GET', 'HEAD', 'OPTIONS'} or path.endswith('/fetch-models')
        if path.startswith('/api/runninghub/workflows'):
            return method not in {'GET', 'HEAD', 'OPTIONS'}
        return path in {'/api/jimeng/login/start', '/api/jimeng/logout'}

    @app.middleware('http')
    async def require_settings_login(request, call_next):
        path = path_of(request)
        if path.startswith('/static/api-settings.html'):
            if not authenticated(request):
                return FileResponse(login_page, media_type='text/html', headers={'Cache-Control': 'no-store'})
            response = await call_next(request)
            response.headers['Cache-Control'] = 'no-store'
            return response
        if protected(path, request.method):
            if not authenticated(request):
                return JSONResponse({'detail': '请先输入密码登录 API 设置'}, status_code=401, headers={'Cache-Control': 'no-store'})
            if request.method not in {'GET', 'HEAD', 'OPTIONS'} and not same_origin(request):
                return JSONResponse({'detail': '请从本网站提交设置'}, status_code=403)
        return await call_next(request)

    @app.post('/api/settings-auth/login')
    async def login(request: Request):
        if not same_origin(request):
            return JSONResponse({'detail': '请从本网站登录'}, status_code=403)
        address = request.client.host if request.client else ''
        now = time.monotonic()
        with lock:
            for key in list(failures):
                failures[key] = [t for t in failures[key] if now - t < 300]
                if not failures[key]:
                    del failures[key]
            if len(failures.get(address, [])) >= 5:
                return JSONResponse({'detail': '尝试次数过多，请五分钟后重试'}, status_code=429)
        try:
            password = (await request.json()).get('password', '')
        except (ValueError, AttributeError):
            password = ''
        valid = False
        if isinstance(password, str) and 0 < len(password) <= 128:
            derived = await asyncio.to_thread(hashlib.pbkdf2_hmac, 'sha256', password.encode(), salt, iterations)
            valid = hmac.compare_digest(derived, expected)
        if not valid:
            with lock:
                failures.setdefault(address, []).append(now)
            return JSONResponse({'detail': '密码不正确'}, status_code=401)
        token = secrets.token_urlsafe(32)
        with lock:
            sessions[hashlib.sha256(token.encode()).hexdigest()] = time.time() + SESSION_SECONDS
            failures.pop(address, None)
        response = JSONResponse({'ok': True}, headers={'Cache-Control': 'no-store'})
        response.set_cookie(COOKIE, token, httponly=True, samesite='strict', secure=request.url.scheme == 'https', path='/')
        return response

    @app.post('/api/settings-auth/logout')
    async def logout(request: Request):
        if not same_origin(request):
            return JSONResponse({'detail': '请从本网站退出'}, status_code=403)
        with lock:
            sessions.pop(session_key(request), None)
        response = JSONResponse({'ok': True}, headers={'Cache-Control': 'no-store'})
        response.delete_cookie(COOKIE, path='/')
        return response
