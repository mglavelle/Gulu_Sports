"""Keeps tracked games fresh from ESPN. Only games used by active events are refreshed."""
import logging
import zoneinfo
from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from . import espn
from .models import Game

log = logging.getLogger(__name__)
ESPN_TZ = zoneinfo.ZoneInfo("America/New_York")  # ESPN's "dates" param is an Eastern calendar day


def tracked_games():
    from events.models import Event

    active = Event.objects.filter(is_active=True)
    return Game.objects.filter(
        Q(slates__event__in=active) | Q(squares_boards__event__in=active)
    ).exclude(espn_id=None).distinct()


def games_needing_refresh(now=None):
    now = now or timezone.now()
    # Unfinished games kicking off within 10 days (keeps odds fresh) plus anything in progress.
    return tracked_games().filter(completed=False, kickoff__lte=now + timedelta(days=10))


def discover_tournament_games(now=None):
    """Pull newly-set NCAA tournament matchups into active takeover pools."""
    from events.models import Event

    now = now or timezone.now()
    pools = list(Event.objects.filter(is_active=True, kind=Event.TAKEOVER))
    if not pools:
        return 0
    today = timezone.localtime(now, ESPN_TZ).date()
    found = 0
    for pool in pools:
        start = max(today - timedelta(days=1), pool.tournament_start())
        end = min(today + timedelta(days=3), pool.tournament_end())
        if start > end:
            continue
        days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
        games = [g for g in espn.import_ncaa_tournament_days(days) if g.season == pool.season]
        slate = pool.main_slate()
        slate.games.add(*games)
        found += len(games)
    return found


def sync(force_all=False):
    from events.models import SiteState

    games = list(tracked_games() if force_all else games_needing_refresh())
    football = {(g.sport, g.season, g.season_type, g.week) for g in games if g.sport != "ncaab"}
    hoops_days = {timezone.localtime(g.kickoff, ESPN_TZ).date() for g in games if g.sport == "ncaab"}
    updated = 0
    for sport, season, stype, week in sorted(football):
        try:
            updated += len(espn.import_scoreboard(sport, season, stype, week))
        except Exception:
            log.exception("ESPN sync failed for %s %s type %s week %s", sport, season, stype, week)
    if hoops_days:
        updated += len(espn.import_ncaa_tournament_days(sorted(hoops_days)))
    try:
        updated += discover_tournament_games()
    except Exception:
        log.exception("Tournament discovery failed")
    SiteState.set("last_sync", timezone.now().isoformat())
    return updated


def next_interval(live_seconds, idle_seconds, now=None):
    now = now or timezone.now()
    soon = games_needing_refresh(now).filter(
        Q(state="in") | Q(kickoff__lte=now + timedelta(minutes=20), kickoff__gte=now - timedelta(hours=5))
    )
    return live_seconds if soon.exists() else idle_seconds
