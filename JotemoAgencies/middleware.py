from django.conf import settings
from django.contrib.sessions.middleware import SessionMiddleware
from django.utils.cache import patch_vary_headers
from django.utils.http import http_date
import time


class RoleSessionMiddleware(SessionMiddleware):
    """
    Uses separate session cookies for Admin ('admin_sessionid') and
    Agent ('agent_sessionid') dashboards so both can stay logged in
    simultaneously in different tabs of the same browser.
    """

    def _get_cookie_name(self, request):
        if hasattr(request, '_session_cookie_name'):
            return request._session_cookie_name
        path = request.path
        if path.startswith('/dashboard/agent/'):
            return 'agent_sessionid'
        if path.startswith('/dashboard/admin/') or path.startswith('/admin/'):
            return 'admin_sessionid'
        # For /logout/?role=admin or /logout/?role=agent
        if path.startswith('/logout/'):
            role = request.GET.get('role')
            if role == 'agent':
                return 'agent_sessionid'
            if role == 'admin':
                return 'admin_sessionid'
        return settings.SESSION_COOKIE_NAME

    def process_request(self, request):
        cookie_name = self._get_cookie_name(request)
        request._session_cookie_name = cookie_name
        session_key = request.COOKIES.get(cookie_name)
        request.session = self.SessionStore(session_key)

    def process_response(self, request, response):
        try:
            accessed = request.session.accessed
            modified = request.session.modified
            empty = request.session.is_empty()
        except AttributeError:
            return response

        cookie_name = self._get_cookie_name(request)

        if cookie_name in request.COOKIES and empty:
            response.delete_cookie(
                cookie_name,
                path=settings.SESSION_COOKIE_PATH,
                domain=settings.SESSION_COOKIE_DOMAIN,
                samesite=settings.SESSION_COOKIE_SAMESITE,
            )
            patch_vary_headers(response, ('Cookie',))
        else:
            if accessed:
                patch_vary_headers(response, ('Cookie',))
            if (modified or settings.SESSION_SAVE_EVERY_REQUEST) and not empty:
                if request.session.get_expire_at_browser_close():
                    max_age = None
                    expires = None
                else:
                    max_age = request.session.get_expiry_age()
                    expires_time = time.time() + max_age
                    expires = http_date(expires_time)
                if response.status_code < 500:
                    request.session.save()
                    response.set_cookie(
                        cookie_name,
                        request.session.session_key,
                        max_age=max_age,
                        expires=expires,
                        domain=settings.SESSION_COOKIE_DOMAIN,
                        path=settings.SESSION_COOKIE_PATH,
                        secure=settings.SESSION_COOKIE_SECURE or None,
                        httponly=settings.SESSION_COOKIE_HTTPONLY or None,
                        samesite=settings.SESSION_COOKIE_SAMESITE,
                    )
        return response
