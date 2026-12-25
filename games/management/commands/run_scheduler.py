import logging
import time

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import close_old_connections

from games.sync import next_interval, sync

log = logging.getLogger("scheduler")


class Command(BaseCommand):
    help = "Loop forever syncing ESPN: every minute while games are live, otherwise every 15 minutes"

    def handle(self, *args, **opts):
        log.info("ESPN scheduler started")
        while True:
            close_old_connections()
            try:
                n = sync()
                wait = next_interval(settings.SYNC_LIVE_INTERVAL, settings.SYNC_IDLE_INTERVAL)
                log.info("Synced %s games; next sync in %ss", n, wait)
            except Exception:
                log.exception("Scheduler iteration failed")
                wait = settings.SYNC_LIVE_INTERVAL
            time.sleep(wait)
