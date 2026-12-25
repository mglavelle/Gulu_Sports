"""Thin client for ESPN's public scoreboard feed (no API key needed)."""
import logging
from datetime import datetime
from decimal import Decimal

import requests
from django.utils import timezone

from .models import Game, Team

log = logging.getLogger(__name__)

BASE = "https://site.api.espn.com/apis/site/v2/sports"
LEAGUE_PATH = {
    "nfl": "football/nfl",
    "cfb": "football/college-football",
    "ncaab": "basketball/mens-college-basketball",
}
# Tournament round from ESPN's note headline -> stored in Game.week
ROUNDS = [("first four", 0), ("1st round", 1), ("first round", 1), ("2nd round", 2), ("second round", 2),
          ("sweet 16", 3), ("elite 8", 4), ("final four", 5), ("national championship", 6)]
ROUND_NAMES = {0: "First Four", 1: "Round of 64", 2: "Round of 32", 3: "Sweet 16", 4: "Elite Eight",
               5: "Final Four", 6: "Championship"}
HEADERS = {"User-Agent": "GuluSports/1.0 (personal pick'em site)"}


def _get(path, params=None):
    resp = requests.get(f"{BASE}/{path}", params=params or {}, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return resp.json()


def fetch_scoreboard(sport, season, season_type, week=None):
    params = {"dates": season, "seasontype": season_type, "limit": 400}
    if week is not None:
        params["week"] = week
    if sport == "cfb":
        params["groups"] = 80  # FBS
    return _get(f"{LEAGUE_PATH[sport]}/scoreboard", params)


def fetch_day(sport, day, groups=None):
    """Scoreboard for one calendar day (ET). Basketball doesn't accept date ranges."""
    params = {"dates": day.strftime("%Y%m%d"), "limit": 400}
    if groups:
        params["groups"] = groups
    return _get(f"{LEAGUE_PATH[sport]}/scoreboard", params)


def fetch_team_schedule(sport, team_abbr, season=None):
    params = {"season": season} if season else {}
    return _get(f"{LEAGUE_PATH[sport]}/teams/{team_abbr}/schedule", params)


def tournament_round(title):
    t = (title or "").lower()
    for needle, rnd in ROUNDS:
        if needle in t:
            return rnd
    return None


def _dt(value):
    # ESPN uses "2026-11-08T18:00Z"
    value = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(value)
    return dt if timezone.is_aware(dt) else timezone.make_aware(dt, timezone.utc)


def _upsert_team(sport, data):
    team, _ = Team.objects.update_or_create(
        sport=sport,
        espn_id=str(data["id"]),
        defaults={
            "abbreviation": data.get("abbreviation") or data.get("shortDisplayName", "")[:12],
            "name": data.get("displayName") or data.get("name", ""),
            "short_name": data.get("shortDisplayName") or data.get("name", ""),
            "logo": data.get("logo") or "",
            "color": (data.get("color") or "")[:8],
        },
    )
    return team


def _int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def parse_event(sport, ev, season=None, season_type=None, week=None):
    """Return a dict of Game fields (plus 'home'/'away' raw team dicts) from one ESPN event."""
    comp = ev["competitions"][0]
    sides = {c["homeAway"]: c for c in comp["competitors"]}
    status = comp.get("status") or ev.get("status") or {}
    stype = status.get("type", {})
    title = ""
    for note in comp.get("notes") or []:
        if note.get("headline"):
            title = note["headline"]
            break
    week_num = (ev.get("week") or {}).get("number") or week or 1
    if sport == "ncaab":
        rnd = tournament_round(title)
        week_num = rnd if rnd is not None else 1
    out = {
        "espn_id": str(ev["id"]),
        "season": (ev.get("season") or {}).get("year") or season,
        "season_type": (ev.get("season") or {}).get("type") or season_type,
        "week": week_num,
        "title": title[:120],
        "neutral_site": bool(comp.get("neutralSite")),
        "kickoff": _dt(comp.get("date") or ev["date"]),
        "state": stype.get("state", "pre"),
        "completed": bool(stype.get("completed")),
        "status_detail": (stype.get("shortDetail") or stype.get("detail") or "")[:80],
        "period": status.get("period") or 0,
        "clock": status.get("displayClock") or "",
        "home_raw": sides["home"]["team"],
        "away_raw": sides["away"]["team"],
    }
    for side in ("home", "away"):
        c = sides[side]
        out[f"{side}_score"] = _int(c.get("score")) if out["state"] != "pre" else None
        out[f"{side}_lines"] = [_int(ls.get("value")) or 0 for ls in c.get("linescores") or []]
        rank = _int((c.get("curatedRank") or {}).get("current"))
        out[f"{side}_rank"] = rank if rank and rank < 99 else None
    odds = (comp.get("odds") or [None])[0]
    if odds:
        out["odds_details"] = (odds.get("details") or "")[:40]
        spread = odds.get("spread")
        if spread is not None:
            spread = abs(Decimal(str(spread)))
            home_fav = (odds.get("homeTeamOdds") or {}).get("favorite")
            away_fav = (odds.get("awayTeamOdds") or {}).get("favorite")
            if home_fav:
                out["home_spread"] = -spread
            elif away_fav:
                out["home_spread"] = spread
            else:
                out["home_spread"] = Decimal("0") if spread == 0 else None
        if odds.get("overUnder") is not None:
            out["over_under"] = Decimal(str(odds["overUnder"]))
    return out


def upsert_game(sport, ev, season=None, season_type=None, week=None):
    data = parse_event(sport, ev, season, season_type, week)
    home = _upsert_team(sport, data.pop("home_raw"))
    away = _upsert_team(sport, data.pop("away_raw"))
    game = Game.objects.filter(espn_id=data["espn_id"]).first()
    if game is None:
        game = Game(sport=sport, home=home, away=away)
    else:
        game.home, game.away = home, away
    locked_before = game.pk is not None and game.is_locked
    for key, value in data.items():
        if game.manual and key in {"state", "completed", "home_score", "away_score", "home_lines", "away_lines",
                                   "status_detail", "period", "clock"}:
            continue
        # Freeze the line once a game has kicked off so ATS picks grade against what people saw.
        if locked_before and key in {"home_spread", "over_under", "odds_details"} and getattr(game, key) not in (None, ""):
            continue
        setattr(game, key, value)
    game.save()
    return game


def import_scoreboard(sport, season, season_type, week=None):
    payload = fetch_scoreboard(sport, season, season_type, week)
    games = []
    for ev in payload.get("events", []):
        try:
            games.append(upsert_game(sport, ev, season, season_type, week))
        except Exception:  # one bad event shouldn't kill the import
            log.exception("Failed to import ESPN event %s", ev.get("id"))
    return games


def is_ncaa_tournament(ev):
    comp = ev["competitions"][0]
    if str((comp.get("tournamentId") or "")) == "22":
        return True
    return any("men's basketball championship" in (n.get("headline") or "").lower() for n in comp.get("notes") or [])


def import_ncaa_tournament_days(days):
    """Import NCAA tournament games for the given dates. Returns list of Games."""
    games = []
    for day in days:
        try:
            payload = fetch_day("ncaab", day, groups=100)
        except requests.RequestException:
            log.exception("ESPN fetch failed for %s", day)
            continue
        for ev in payload.get("events", []):
            if not is_ncaa_tournament(ev):
                continue
            try:
                games.append(upsert_game("ncaab", ev, season_type=3))
            except Exception:
                log.exception("Failed to import ESPN event %s", ev.get("id"))
    return games


def calendar(sport, season):
    """Week list for a season: [(season_type, week, label), ...]."""
    try:
        payload = fetch_scoreboard(sport, season, 2, 1)
    except requests.RequestException:
        return []
    out = []
    for block in (payload.get("leagues") or [{}])[0].get("calendar") or []:
        if not isinstance(block, dict):
            continue
        stype = _int(block.get("value"))
        if stype not in (2, 3):
            continue
        for entry in block.get("entries") or []:
            out.append((stype, _int(entry.get("value")), entry.get("label", "")))
    return out
