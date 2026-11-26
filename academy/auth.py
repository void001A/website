"""Django credential checking with plain Python users and revocable memory tokens.

The contrib.auth app/User/Permission models and ORM-based backends are not installed.
"""
import os
import secrets
import time
from dataclasses import dataclass
from functools import wraps
from threading import RLock
from urllib.parse import urlencode

from django.contrib.auth.hashers import check_password, make_password
from django.http import HttpResponseForbidden
from django.middleware.csrf import rotate_token
from django.shortcuts import redirect


@dataclass
class DemoUser:
    id: str = ''
    email: str = ''
    name: str = ''
    password: str = ''
    is_staff: bool = False
    username: str = ''

    @property
    def is_authenticated(self):
        return bool(self.id)

    @property
    def is_active(self):
        return self.is_authenticated

    def has_perm(self, permission):
        return self.is_staff and permission in {
            'manage.courses', 'manage.packages', 'manage.categories', 'manage.instructors',
            'manage.prices', 'manage.enrollments', 'manage.contacts', 'manage.content', 'manage.posts',
            'manage.comments',
        }


class MemoryIdentity:
    def __init__(self):
        self.lock = RLock()
        self.users = {}
        self.tokens = {}
        self.failures = {}
        self.dummy_hash = make_password(secrets.token_urlsafe(24))
        # Simple local admin: username "admin" with the password "123456" unless overridden.
        password = os.environ.get('EDUTHINK_ADMIN_PASSWORD') or '123456'
        self.users['admin'] = DemoUser('admin', os.environ.get('EDUTHINK_ADMIN_EMAIL', 'admin@eduthink.test').lower(),
                                       'مدیر نسخه نمایشی', make_password(password), True, 'admin')

    def register(self, email, name, password):
        with self.lock:
            if any(u.email == email.lower() for u in self.users.values()):
                raise ValueError('این ایمیل در همین اجرای نمایشی ثبت شده است.')
            if len(self.users) >= 1000:
                raise ValueError('ظرفیت حساب‌های نمایشی تکمیل شده است.')
            key = secrets.token_hex(16)
            user = DemoUser(key, email.lower(), name, make_password(password))
            self.users[key] = user
            return user

    def resolve(self, token):
        with self.lock:
            entry = self.tokens.get(token)
            if entry and entry[1] > time.time():
                return self.users.get(entry[0], DemoUser())
            self.tokens.pop(token, None)
            return DemoUser()


identity = MemoryIdentity()


class MemoryBackend:
    def authenticate(self, request, username=None, password=None):
        with identity.lock:
            now = time.time()
            identity.failures = {k: v for k, v in identity.failures.items() if now - v[0] < 300}
            # Limit aggregate attempts by client address; rotating emails cannot bypass it.
            address = request.META.get('REMOTE_ADDR', '') if request else 'local'
            entry = identity.failures.get(address, (now, 0))
            if entry[1] >= 12:
                return None
            key = (username or '').strip().lower()
            user = next((u for u in identity.users.values() if u.email == key or (u.username and u.username == key)), None)
            valid = check_password(password or '', user.password if user else identity.dummy_hash)
            if valid and user:
                identity.failures.pop(address, None)
                return user
            if len(identity.failures) < 1000:
                identity.failures[address] = (entry[0], entry[1] + 1)
            return None

    def get_user(self, user_id):
        return identity.users.get(user_id)


def sign_in(request, user):
    sign_out(request)
    token = secrets.token_urlsafe(32)
    with identity.lock:
        identity.tokens = {k: v for k, v in identity.tokens.items() if v[1] > time.time()}
        if len(identity.tokens) >= 2000:
            identity.tokens.pop(next(iter(identity.tokens)))
        identity.tokens[token] = (user.id, time.time() + 7200)
    request.session['demo_token'] = token
    request.session.set_expiry(7200)
    rotate_token(request)


def sign_out(request):
    with identity.lock:
        identity.tokens.pop(request.session.get('demo_token'), None)
    request.session.flush()
    rotate_token(request)


class DemoAuthenticationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.user = identity.resolve(request.session.get('demo_token'))
        response = self.get_response(request)
        if request.user.is_authenticated or request.path.startswith(('/manage/', '/account/', '/enroll/')):
            response['Cache-Control'] = 'no-store'
        return response


def require_user(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('/login.html?' + urlencode({'next': request.get_full_path()}))
        return view(request, *args, **kwargs)
    return wrapped


def require_staff(permission=None):
    def decorator(view):
        @wraps(view)
        @require_user
        def wrapped(request, *args, **kwargs):
            if not request.user.is_staff or (permission and not request.user.has_perm(permission)):
                return HttpResponseForbidden('شما اجازه دسترسی به مدیریت را ندارید.', content_type='text/plain; charset=utf-8')
            return view(request, *args, **kwargs)
        return wrapped
    return decorator
