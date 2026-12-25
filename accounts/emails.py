from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def password_link(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return settings.SITE_URL + reverse("password_reset_confirm", args=[uid, token])


def send_invite(user, invited_by):
    ctx = {"user": user, "invited_by": invited_by, "link": password_link(user), "SITE_NAME": settings.SITE_NAME,
           "SITE_URL": settings.SITE_URL}
    body = render_to_string("registration/invite_email.txt", ctx)
    send_mail(f"You're invited to {settings.SITE_NAME}", body, None, [user.email])
