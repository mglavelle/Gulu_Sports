import os

from django.core.management.base import BaseCommand

from accounts.models import User


class Command(BaseCommand):
    help = "Create the first commissioner from ADMIN_EMAIL / ADMIN_PASSWORD if they don't exist yet"

    def handle(self, *args, **opts):
        email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD") or ""
        if not email:
            return
        if User.objects.filter(email__iexact=email).exists():
            self.stdout.write(f"Admin {email} already exists")
            return
        if not password:
            self.stderr.write("ADMIN_PASSWORD is required to create the first admin")
            return
        User.objects.create_superuser(email=email, password=password,
                                      display_name=os.environ.get("ADMIN_NAME") or "Commissioner")
        self.stdout.write(self.style.SUCCESS(f"Created admin {email}"))
