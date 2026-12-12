from rest_framework.authentication import SessionAuthentication


class LocalSessionAuthentication(SessionAuthentication):
    """CSRF for a single-user app with no login.

    DRF marks API views as csrf_exempt and SessionAuthentication only checks
    CSRF after a user is logged in. This class checks CSRF first, then leaves
    the request anonymous. Other local programs can still call the API if they
    can read the CSRF cookie; that limitation is documented because there is
    no account system.
    """

    def authenticate(self, request):
        self.enforce_csrf(request)
        user = getattr(request._request, "user", None)
        if user is None or not getattr(user, "is_authenticated", False):
            return None
        return (user, None)
