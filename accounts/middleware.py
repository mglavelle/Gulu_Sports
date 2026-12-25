from django.utils import timezone


class UserTimezoneMiddleware:
    """Show every time in the signed-in user's own timezone."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        tz = user.tzinfo if user is not None and user.is_authenticated else None
        if tz:
            timezone.activate(tz)
        else:
            timezone.deactivate()
        return self.get_response(request)
