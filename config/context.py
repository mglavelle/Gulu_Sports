from django.conf import settings


def site(request):
    return {
        "SITE_NAME": settings.SITE_NAME,
        "REGISTRATION_OPEN": settings.REGISTRATION_OPEN,
    }
