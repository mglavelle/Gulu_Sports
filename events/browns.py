"""Will The Cleveland Browns Win? A public page with live ESPN data and a deadpan answer."""
import logging
import random
from datetime import datetime, timedelta

from django.core.cache import cache
from django.shortcuts import render
from django.utils import timezone

from games import espn

log = logging.getLogger(__name__)
TEAM = "cle"


def _when(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _score(c):
    sc = c.get("score")
    if isinstance(sc, dict):
        sc = sc.get("displayValue") or sc.get("value")
    try:
        return int(float(sc))
    except (TypeError, ValueError):
        return None


def load():
    data = cache.get("browns")
    if data:
        return data
    raw = espn.fetch_team_schedule("nfl", TEAM)
    team = raw.get("team") or {}
    games = []
    for ev in raw.get("events") or []:
        comp = ev["competitions"][0]
        me = next(c for c in comp["competitors"] if c["team"]["abbreviation"].lower() == TEAM)
        opp = next(c for c in comp["competitors"] if c is not me)
        st = (comp.get("status") or {}).get("type") or {}
        games.append({
            "id": ev["id"],
            "when": _when(comp.get("date") or ev["date"]),
            "home": me.get("homeAway") == "home",
            "opp": opp["team"].get("displayName") or opp["team"].get("abbreviation"),
            "opp_abbr": opp["team"].get("abbreviation"),
            "opp_logo": ((opp["team"].get("logos") or [{}])[0].get("href") or opp["team"].get("logo") or ""),
            "state": st.get("state", "pre"),
            "detail": st.get("shortDetail") or st.get("detail") or "",
            "us": _score(me),
            "them": _score(opp),
            "won": me.get("winner"),
            "week": (ev.get("week") or {}).get("number"),
            "stype": (ev.get("seasonType") or {}).get("type"),
            "season": (ev.get("season") or {}).get("year"),
        })
    data = {"record": team.get("recordSummary") or "", "logo": team.get("logo") or "", "games": games}
    nxt = next((g for g in games if g["state"] != "post"), None)
    if nxt and nxt["week"] and nxt["stype"]:
        try:
            sb = espn.fetch_scoreboard("nfl", nxt["season"], nxt["stype"], nxt["week"])
            ev = next((e for e in sb.get("events", []) if e["id"] == nxt["id"]), None)
            if ev:
                parsed = espn.parse_event("nfl", ev)
                spread = parsed.get("home_spread")
                if spread is not None:
                    nxt["spread"] = float(spread) if nxt["home"] else -float(spread)
                if parsed["state"] != "pre":
                    nxt["state"] = parsed["state"]
                    nxt["detail"] = parsed["status_detail"]
                    nxt["us"] = parsed["home_score"] if nxt["home"] else parsed["away_score"]
                    nxt["them"] = parsed["away_score"] if nxt["home"] else parsed["home_score"]
        except Exception:
            log.exception("Browns odds lookup failed")
    live = nxt and nxt["state"] == "in"
    cache.set("browns", data, 60 if live else 600)
    return data


FAVORED = [
    "Vegas has them favored by {x}. Vegas has never watched the Browns.",
    "Favored by {x}. That's how they get you.",
    "Favored by {x}, which historically means nothing.",
]
DOG = [
    "+{x} underdogs. Even the sportsbooks agree.",
    "Getting {x} points. They'll need more.",
]
WINNING_RECORD = "They're {r}. Something is wrong. Stay vigilant."


def verdict(data, now=None):
    now = now or timezone.now()
    games = data["games"]
    played = [g for g in games if g["state"] == "post"]
    last = played[-1] if played else None
    nxt = next((g for g in games if g["state"] != "post"), None)
    rng = random.Random(now.strftime("%Y%m%d%H"))  # quip stays stable for an hour

    if nxt and nxt["state"] == "in":
        us, them = nxt["us"] or 0, nxt["them"] or 0
        score = f"{us}–{them} vs {nxt['opp']}, {nxt['detail']}."
        if us > them:
            return {"answer": "...maybe?", "tone": "maybe", "line": f"Up {score} Don't look directly at it."}
        if us < them:
            return {"answer": "No.", "tone": "no", "line": f"Down {score} As foretold."}
        return {"answer": "Not yet.", "tone": "maybe", "line": f"Tied {score} Brace yourself."}

    if last and last["won"] and now - last["when"] < timedelta(days=4):
        return {"answer": "YES!", "tone": "yes",
                "line": f"They actually beat the {last['opp']} {last['us']}–{last['them']}. Savor it. It won't last."}

    if not nxt:
        return {"answer": "No.", "tone": "no", "line": f"They're not even playing. Season's over at {data['record']}."}

    spread = nxt.get("spread")
    if spread is None:
        line = "No line yet. The oddsmakers are still laughing."
    elif spread < 0:
        line = rng.choice(FAVORED).format(x=f"{abs(spread):g}")
    elif spread > 0:
        line = rng.choice(DOG).format(x=f"{spread:g}")
    else:
        line = "It's a pick'em. So, no."
    if last and not last["won"] and now - last["when"] < timedelta(days=4):
        line = f"Lost to the {last['opp']} {last['them']}–{last['us']}. " + line
    return {"answer": "No.", "tone": "no", "line": line}


def page(request):
    try:
        data = load()
    except Exception:
        log.exception("Browns schedule fetch failed")
        return render(request, "events/browns.html", {"v": {"answer": "No.", "tone": "no",
                      "line": "ESPN is down, but the answer doesn't need data."}, "data": None})
    v = verdict(data)
    games = data["games"]
    played = [g for g in games if g["state"] == "post"]
    nxt = next((g for g in games if g["state"] != "post"), None)
    wins = [g for g in played if g["won"]]
    extra = None
    try:
        w, l = (int(x) for x in data["record"].split("-")[:2])
        if w > l and v["tone"] == "no":
            extra = WINNING_RECORD.format(r=data["record"])
    except ValueError:
        pass
    return render(request, "events/browns.html", {
        "v": v, "data": data, "next": nxt, "recent": played[-5:][::-1], "extra": extra,
        "since_win": (timezone.now() - wins[-1]["when"]).days if wins else None,
    })
