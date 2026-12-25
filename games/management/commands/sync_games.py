from django.core.management.base import BaseCommand

from games.sync import sync


class Command(BaseCommand):
    help = "Refresh scores/odds from ESPN for games used by active events"

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Refresh every tracked game, even finished ones")

    def handle(self, *args, **opts):
        n = sync(force_all=opts["all"])
        self.stdout.write(self.style.SUCCESS(f"Synced {n} games"))
