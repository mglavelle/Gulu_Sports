from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Event, Pick, Slate, Square, SquaresBoard, Tiebreaker
from .picks import save_picks
from .scoring import season_table, slate_table, squares_results, takeover_replay


def member_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, slug, *args, **kwargs):
        event = get_object_or_404(Event, slug=slug)
        if not event.is_member(request.user):
            raise Http404("Not a member of this event")
        request.event = event
        return view(request, event, *args, **kwargs)

    return wrapper


def memberships(event):
    return list(event.memberships.select_related("user"))


# ------------------------------------------------------------------ home
@login_required
def home(request):
    mine = Event.objects.filter(memberships__user=request.user).distinct()
    cards = []
    for ev in mine:
        card = {"event": ev}
        if ev.kind == Event.PICKEM:
            slate = current_slate(ev)
            card["slate"] = slate
            if slate:
                games = list(slate.games.all())
                picked = Pick.objects.filter(slate=slate, user=request.user).count()
                open_games = [g for g in games if not g.is_locked]
                card["picked"] = picked
                card["total"] = len(games)
                card["next_lock"] = min((g.kickoff for g in open_games), default=None)
                card["needs_picks"] = bool(open_games) and picked < len(games)
        elif ev.kind == Event.SQUARES:
            board = getattr(ev, "board", None)
            card["board"] = board
            if board:
                card["my_squares"] = board.squares.filter(user=request.user).count()
        elif ev.kind == Event.TAKEOVER:
            owners, alive, _, _ = takeover_replay(ev)
            card["alive"] = sum(1 for t in alive if owners.get(t) and owners[t].pk == request.user.pk)
        cards.append(card)
    others = Event.objects.filter(is_active=True).exclude(pk__in=[c["event"].pk for c in cards]) \
        if request.user.is_staff else Event.objects.none()
    return render(request, "events/home.html", {"cards": cards, "others": others})


@member_required
def event_detail(request, event):
    if event.kind == Event.SQUARES:
        return squares(request, event.slug)
    if event.kind == Event.TAKEOVER:
        return takeover(request, event.slug)
    slate = current_slate(event)
    if slate is None:
        return render(request, "events/empty.html", {"event": event})
    return redirect("slate", event.slug, slate.pk)


def current_slate(event):
    """The first slate with games still to play, else the last slate."""
    slates = list(event.slates.prefetch_related("games"))
    if not slates:
        return None
    now = timezone.now()
    for s in slates:
        games = list(s.games.all())
        if games and any(not g.completed and g.kickoff > now - timezone.timedelta(hours=6) for g in games):
            return s
    return slates[-1]


def slate_nav(event, slate):
    games = list(slate.games.all()) if slate else []
    open_kicks = [g.kickoff for g in games if not g.is_locked]
    return {"slates": list(event.slates.all()), "slate": slate, "next_lock": min(open_kicks, default=None)}


PENNANT_TONES = ["felt", "royal", "slate"]


def pennant_rows(rows, user, limit=5):
    """Top of a ranked table as pennants; a pennant's length is that player's points."""
    top = rows[:limit]
    if user.is_authenticated and not any(r.user.pk == user.pk for r in top):
        mine = next((r for r in rows if r.user.pk == user.pk), None)
        if mine:
            top = top[:limit - 1] + [mine]
    best = max((r.points for r in rows), default=0) or 1
    out = []
    for i, r in enumerate(top):
        out.append({"label": r.label, "points": r.points, "rank": r.rank, "me": r.user.pk == user.pk,
                    "tone": PENNANT_TONES[i % len(PENNANT_TONES)], "len": max(round(100 * r.points / best), 0)})
    return out


# ------------------------------------------------------------------ pick'em
@member_required
def slate_view(request, event, slate_id):
    slate = get_object_or_404(Slate, pk=slate_id, event=event)
    if request.method == "POST":
        if not event.memberships.filter(user=request.user).exists():
            messages.error(request, "Only members can make picks.")
            return redirect("slate", event.slug, slate.pk)
        errors = save_picks(slate, request.user, request.POST)
        if errors:
            for e in errors:
                messages.error(request, e)
        else:
            messages.success(request, "Picks saved.")
            return redirect("slate", event.slug, slate.pk)

    games = list(slate.ordered_games())
    picks = {p.game_id: p for p in Pick.objects.filter(slate=slate, user=request.user)}
    if request.method == "POST":  # re-show what they submitted on error
        for g in games:
            if g.is_locked:
                continue
            side = request.POST.get(f"side_{g.id}")
            conf = request.POST.get(f"conf_{g.id}")
            picks[g.id] = Pick(game=g, side=side or "", confidence=int(conf) if (conf or "").isdigit() else None)
    tb = Tiebreaker.objects.filter(slate=slate, user=request.user).first()
    tb_game = slate.get_tiebreaker_game() if event.use_tiebreaker else None
    locked_points = sorted(p.confidence for gid, p in picks.items()
                           if p.confidence and any(g.id == gid and g.is_locked for g in games))
    rows = [{"game": g, "pick": picks.get(g.id)} for g in games]
    _, season_rows = season_table(event, memberships(event))
    used = sorted({p.confidence for p in picks.values() if p.confidence})
    ctx = {
        "pennants": pennant_rows(season_rows, request.user),
        "budget_total": len(games), "budget_used": len(used), "budget_left": len(games) - len(used), "budget_range": range(1, len(games) + 1),
        "event": event, "rows": rows, "n": len(games), "tb": tb, "tb_game": tb_game,
        "locked_points": locked_points, "points_range": range(len(games), 0, -1),
        "free_points": [p for p in range(len(games), 0, -1) if p not in locked_points],
        "any_live": any(g.is_live for g in games),
        "open_count": sum(1 for g in games if not g.is_locked),
        "tab": "picks", **slate_nav(event, slate),
    }
    if request.method == "POST":
        ctx["tb_value"] = request.POST.get("tiebreaker", "")
    return render(request, "events/slate.html", ctx)


@member_required
def slate_grid(request, event, slate_id):
    slate = get_object_or_404(Slate, pk=slate_id, event=event)
    games, rows = slate_table(slate, memberships(event))
    tb_game = slate.get_tiebreaker_game() if event.use_tiebreaker else None
    return render(request, "events/grid.html", {
        "event": event, "games": games, "rows": rows, "tb_game": tb_game, "tab": "grid", **slate_nav(event, slate),
        "any_live": any(g.is_live for g in games),
    })


@member_required
def standings(request, event):
    slates, rows = season_table(event, memberships(event))
    cur = current_slate(event)
    best = max((r.points for r in rows), default=0) or 1
    for r in rows:
        r.len = round(100 * r.points / best)
    return render(request, "events/standings.html", {
        "event": event, "slates": slates, "rows": rows, "tab": "standings", **slate_nav(event, cur),
    })


# ------------------------------------------------------------------ squares
@member_required
def squares(request, event):
    board = getattr(event, "board", None)
    if board is None:
        return render(request, "events/empty.html", {"event": event})
    board.ensure_squares()
    cells = {(s.row, s.col): s for s in board.squares.select_related("user")}
    results = squares_results(board)
    winners = {}
    for r in results:
        if r["row"] is not None:
            winners.setdefault((r["row"], r["col"]), []).append(r)
            r["owner"] = cells[(r["row"], r["col"])].user
    grid = []
    for r in range(10):
        grid.append({
            "digit": board.row_digits[r] if board.numbers_drawn else None,
            "cells": [{"sq": cells[(r, c)], "wins": winners.get((r, c), [])} for c in range(10)],
        })
    mine = sum(1 for s in cells.values() if s.user_id == request.user.id)
    counts = {}
    for s in cells.values():
        if s.user_id:
            counts.setdefault(s.user, 0)
            counts[s.user] += 1
    return render(request, "events/squares.html", {
        "event": event, "board": board, "grid": grid, "results": results, "mine": mine,
        "counts": sorted(counts.items(), key=lambda kv: (-kv[1], str(kv[0]))),
        "cols": board.col_digits if board.numbers_drawn else [None] * 10,
        "game": board.game, "taken": sum(1 for s in cells.values() if s.user_id),
    })


@require_POST
@member_required
def square_toggle(request, event, row, col):
    board = get_object_or_404(SquaresBoard, event=event)
    if not board.is_open or board.numbers_drawn:
        messages.error(request, "The board is locked.")
        return redirect("event", event.slug)
    if not event.memberships.filter(user=request.user).exists():
        messages.error(request, "Only members can claim squares.")
        return redirect("event", event.slug)
    with transaction.atomic():
        sq = Square.objects.select_for_update().get(board=board, row=row, col=col)
        if sq.user_id == request.user.id:
            sq.user, sq.claimed_at = None, None
            sq.save()
        elif sq.user_id is None:
            if board.max_per_user and board.squares.filter(user=request.user).count() >= board.max_per_user:
                messages.error(request, f"You can only claim {board.max_per_user} squares.")
            else:
                sq.user, sq.claimed_at = request.user, timezone.now()
                sq.save()
        else:
            messages.error(request, "Someone already grabbed that square.")
    return redirect("event", event.slug)


# ------------------------------------------------------------------ takeover
@member_required
def takeover(request, event):
    owners, alive, log, teams = takeover_replay(event)
    from games.espn import ROUND_NAMES

    slate = event.slates.first()
    games = list(slate.ordered_games()) if slate else []
    seeds = {}
    for g in games:
        if g.home_rank:
            seeds.setdefault(g.home_id, g.home_rank)
        if g.away_rank:
            seeds.setdefault(g.away_id, g.away_rank)

    board = {}
    for m in memberships(event):
        board[m.user.pk] = {"member": m, "alive": [], "original": []}
    for o in event.ownerships.select_related("team", "user"):
        if o.user_id in board:
            board[o.user_id]["original"].append(o.team)
    for tid in alive:
        u = owners.get(tid)
        if u and u.pk in board:
            board[u.pk]["alive"].append(teams[tid])
    table = sorted(board.values(), key=lambda b: (-len(b["alive"]), -len(b["original"]), b["member"].label.lower()))
    champ = next((e for e in log if e["game"].week == 6), None)

    # owner of each side *going into* each game
    replay_owners = {o.team_id: o.user for o in event.ownerships.select_related("user")}
    by_game = {e["game"].id: e for e in log}
    game_rows = []
    for g in games:
        game_rows.append({
            "game": g,
            "home_owner": replay_owners.get(g.home_id),
            "away_owner": replay_owners.get(g.away_id),
            "result": by_game.get(g.id),
            "round": ROUND_NAMES.get(g.week, f"Round {g.week}"),
        })
        res = by_game.get(g.id)
        if res:
            replay_owners[res["winner"].id] = res["to_owner"]
    game_rows.reverse()  # newest first
    upcoming = [r for r in game_rows if not r["game"].is_final][::-1]
    finished = [r for r in game_rows if r["game"].is_final]
    return render(request, "events/takeover.html", {
        "event": event, "table": table, "upcoming": upcoming, "finished": finished, "champ": champ,
        "seeds": seeds, "takeovers": sum(1 for e in log if e["takeover"]), "alive_count": len(alive),
    })
