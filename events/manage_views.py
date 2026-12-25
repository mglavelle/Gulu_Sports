"""Commissioner (staff) tools."""
import random
from datetime import timedelta

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordResetForm
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.emails import send_invite
from accounts.forms import InviteForm
from games import espn
from games.models import Game
from games.sync import sync

from .forms import BoardForm, EventCreateForm, EventSettingsForm, ScoreboardQueryForm
from .models import Event, Membership, SiteState, Slate, Square, SquaresBoard, TeamOwnership

User = get_user_model()
commish = staff_member_required(login_url="login")


@commish
def dashboard(request):
    return render(request, "commish/dashboard.html", {
        "events": Event.objects.all().prefetch_related("memberships"),
        "user_count": User.objects.filter(is_active=True).count(),
        "last_sync": SiteState.last_sync(),
        "live": Game.objects.filter(state="in").count(),
    })


@require_POST
@commish
def sync_now(request):
    n = sync(force_all=bool(request.POST.get("all")))
    messages.success(request, f"Synced {n} games from ESPN.")
    return redirect(request.POST.get("next") or "commish")


# ------------------------------------------------------------------ users
@commish
def users(request):
    form = InviteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.create_user(email=form.cleaned_data["email"], display_name=form.cleaned_data["display_name"],
                                        timezone=form.cleaned_data["timezone"])
        try:
            send_invite(user, request.user)
            messages.success(request, f"Invite sent to {user.email}.")
        except Exception as e:  # SMTP misconfig shouldn't lose the user
            messages.warning(request, f"Created {user.email}, but the email failed: {e}")
        return redirect("commish_users")
    people = User.objects.all().prefetch_related("memberships__event").order_by("-is_active", "display_name")
    return render(request, "commish/users.html", {"form": form, "people": people,
                                                  "events": Event.objects.filter(is_active=True)})


@require_POST
@commish
def user_action(request, pk):
    user = get_object_or_404(User, pk=pk)
    action = request.POST.get("action")
    if action == "reset":
        form = PasswordResetForm({"email": user.email})
        if user.has_usable_password() and form.is_valid():
            form.save(request=request, email_template_name="registration/password_reset_email.txt",
                      subject_template_name="registration/password_reset_subject.txt")
        else:
            send_invite(user, request.user)
        messages.success(request, f"Sent a password link to {user.email}.")
    elif action == "toggle_active" and user != request.user:
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        messages.success(request, f"{user} is now {'active' if user.is_active else 'disabled'}.")
    elif action == "toggle_staff" and user != request.user:
        user.is_staff = not user.is_staff
        user.save(update_fields=["is_staff"])
        messages.success(request, f"{user} is {'now a commissioner' if user.is_staff else 'no longer a commissioner'}.")
    elif action == "add_event":
        ev = get_object_or_404(Event, pk=request.POST.get("event"))
        Membership.objects.get_or_create(event=ev, user=user)
        messages.success(request, f"Added {user} to {ev}.")
    return redirect("commish_users")


# ------------------------------------------------------------------ events
@commish
def event_create(request):
    form = EventCreateForm(request.POST or None, initial={"season": timezone.now().year})
    if request.method == "POST" and form.is_valid():
        ev = form.save()
        if ev.kind == Event.SQUARES:
            SquaresBoard.objects.create(event=ev).ensure_squares()
        if ev.kind == Event.TAKEOVER:
            ev.main_slate()
        messages.success(request, f"Created {ev}. Next: add members and games.")
        return redirect("commish_event", ev.slug)
    return render(request, "commish/event_create.html", {"form": form})


@commish
def event_manage(request, slug):
    ev = get_object_or_404(Event, slug=slug)
    form = EventSettingsForm(request.POST or None, instance=ev, prefix="ev")
    if request.method == "POST" and "save_settings" in request.POST and form.is_valid():
        form.save()
        messages.success(request, "Settings saved.")
        return redirect("commish_event", ev.slug)
    members = ev.memberships.select_related("user")
    ctx = {
        "event": ev, "form": form, "members": members,
        "non_members": User.objects.filter(is_active=True).exclude(memberships__event=ev),
    }
    if ev.kind == Event.PICKEM:
        ctx["slates"] = ev.slates.prefetch_related("games")
        ctx["query"] = ScoreboardQueryForm(initial={"sport": ev.sport, "season": ev.season,
                                                    "season_type": 3 if ev.sport == "cfb" else 2})
    elif ev.kind == Event.SQUARES:
        board, _ = SquaresBoard.objects.get_or_create(event=ev)
        board.ensure_squares()
        ctx["board"] = board
        ctx["board_form"] = BoardForm(instance=board, prefix="b")
        ctx["query"] = ScoreboardQueryForm(initial={"sport": ev.sport if ev.sport != "ncaab" else "nfl",
                                                    "season": ev.season, "season_type": 3})
        ctx["squares"] = board.squares.select_related("user")
    elif ev.kind == Event.TAKEOVER:
        slate = ev.main_slate()
        ctx["games"] = slate.ordered_games()
        ctx["ownerships"] = ev.ownerships.select_related("team", "user").order_by("team__name")
    return render(request, "commish/event.html", ctx)


@require_POST
@commish
def members_update(request, slug):
    ev = get_object_or_404(Event, slug=slug)
    action = request.POST.get("action")  # last value wins, so a clicked remove button beats the hidden "save"
    if action == "add":
        ids = request.POST.getlist("users")
        for u in User.objects.filter(pk__in=ids):
            Membership.objects.get_or_create(event=ev, user=u)
        messages.success(request, f"Added {len(ids)} member(s).")
    elif action == "save":
        for m in ev.memberships.all():
            m.team_name = request.POST.get(f"team_{m.pk}", m.team_name)[:60]
            m.paid = bool(request.POST.get(f"paid_{m.pk}"))
            m.save()
        messages.success(request, "Members saved.")
    elif action and action.startswith("remove:"):
        ev.memberships.filter(pk=action.split(":", 1)[1]).delete()
        messages.success(request, "Member removed.")
    return redirect("commish_event", ev.slug)


# ------------------------------------------------------------------ ESPN import
@commish
def import_games(request, slug):
    """Step 1: query ESPN, show games. Step 2 (POST with game ids): attach to a slate or board."""
    ev = get_object_or_404(Event, slug=slug)
    if request.method == "POST" and request.POST.get("step") == "attach":
        ids = request.POST.getlist("games")
        games = list(Game.objects.filter(pk__in=ids))
        if ev.kind == Event.SQUARES:
            board = ev.board
            board.game = games[0] if games else None
            board.save()
            messages.success(request, f"Board game set to {board.game}.")
        else:
            slate_id = request.POST.get("slate")
            if slate_id:
                slate = get_object_or_404(Slate, pk=slate_id, event=ev)
            else:
                order = (ev.slates.order_by("-order").values_list("order", flat=True).first() or 0) + 1
                slate = Slate.objects.create(event=ev, name=request.POST.get("name") or "New slate", order=order)
            slate.games.add(*games)
            messages.success(request, f"Added {len(games)} games to {slate.name}.")
        return redirect("commish_event", ev.slug)

    form = ScoreboardQueryForm(request.GET or None)
    games, name = [], ""
    if form.is_valid():
        d = form.cleaned_data
        try:
            games = espn.import_scoreboard(d["sport"], d["season"], d["season_type"], d["week"])
        except Exception as e:
            messages.error(request, f"ESPN request failed: {e}")
        if d["sport"] == "cfb" and d["season_type"] == 3:
            name = "Bowl Season"
        elif d["season_type"] == 3:
            name = f"Playoffs week {d['week'] or ''}".strip()
        else:
            name = f"Week {d['week']}" if d["week"] else "Games"
    existing = set(Game.objects.filter(slates__event=ev).values_list("pk", flat=True))
    return render(request, "commish/import.html", {
        "event": ev, "form": form, "games": games, "name": name, "existing": existing,
        "slates": ev.slates.all(), "single": ev.kind == Event.SQUARES,
    })


@require_POST
@commish
def slate_update(request, slug, slate_id):
    ev = get_object_or_404(Event, slug=slug)
    slate = get_object_or_404(Slate, pk=slate_id, event=ev)
    action = request.POST.get("action")
    if action == "delete":
        slate.delete()
        messages.success(request, "Slate deleted.")
    elif action == "rename":
        slate.name = request.POST.get("name", slate.name)[:60]
        tb = request.POST.get("tiebreaker")
        slate.tiebreaker_game = slate.games.filter(pk=tb).first() if tb else None
        slate.save()
        messages.success(request, "Slate saved.")
    elif action == "remove_game":
        slate.games.remove(request.POST.get("game"))
        messages.success(request, "Game removed.")
    return redirect("commish_event", ev.slug)


@require_POST
@commish
def game_update(request, slug, game_id):
    """Quick manual overrides for spread / score from the commish pages."""
    ev = get_object_or_404(Event, slug=slug)
    g = get_object_or_404(Game, pk=game_id)
    for field in ("home_spread",):
        raw = request.POST.get(field, "").strip()
        if raw != "":
            try:
                setattr(g, field, round(float(raw) * 2) / 2)
            except ValueError:
                messages.error(request, "Spread must be a number like -6.5")
                return redirect("commish_event", ev.slug)
    g.save()
    messages.success(request, f"Updated {g}.")
    return redirect("commish_event", ev.slug)


# ------------------------------------------------------------------ squares
@require_POST
@commish
def board_update(request, slug):
    ev = get_object_or_404(Event, slug=slug)
    board = ev.board
    action = request.POST.get("action")
    if action == "settings":
        form = BoardForm(request.POST, instance=board, prefix="b")
        if form.is_valid():
            form.save()
            messages.success(request, "Board saved.")
    elif action == "draw":
        digits = list(range(10))
        board.row_digits = random.sample(digits, 10)
        board.col_digits = random.sample(digits, 10)
        board.is_open = False
        board.save()
        messages.success(request, "Numbers drawn. The board is locked.")
    elif action == "clear_numbers":
        board.row_digits, board.col_digits = [], []
        board.save()
        messages.success(request, "Numbers cleared.")
    elif action == "assign":
        sq = get_object_or_404(Square, board=board, row=request.POST.get("row"), col=request.POST.get("col"))
        uid = request.POST.get("user")
        sq.user = User.objects.filter(pk=uid).first() if uid else None
        sq.claimed_at = timezone.now() if sq.user else None
        sq.save()
        messages.success(request, "Square updated.")
    elif action == "fill_random":
        members = [m.user for m in ev.memberships.select_related("user")]
        empty = list(board.squares.filter(user=None))
        random.shuffle(empty)
        for i, sq in enumerate(empty):
            if not members:
                break
            sq.user = members[i % len(members)]
            sq.claimed_at = timezone.now()
        Square.objects.bulk_update(empty, ["user", "claimed_at"])
        messages.success(request, f"Filled {len(empty)} empty squares evenly among members.")
    return redirect("commish_event", ev.slug)


# ------------------------------------------------------------------ takeover
@require_POST
@commish
def takeover_update(request, slug):
    ev = get_object_or_404(Event, slug=slug)
    action = request.POST.get("action")
    slate = ev.main_slate()
    if action == "import":
        start, end = ev.tournament_start(), ev.tournament_end()
        days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
        games = [g for g in espn.import_ncaa_tournament_days(days) if g.season == ev.season]
        slate.games.add(*games)
        messages.success(request, f"Imported {len(games)} tournament games. New matchups are added automatically.")
    elif action == "deal":
        members = [m.user for m in ev.memberships.select_related("user")]
        teams = {}
        for g in slate.games.select_related("home", "away").filter(week__lte=1):
            teams[g.home_id] = g.home
            teams[g.away_id] = g.away
        if not members or not teams:
            messages.error(request, "Need members and imported first-round games before dealing.")
            return redirect("commish_event", ev.slug)
        pool = list(teams.values())
        random.shuffle(pool)
        random.shuffle(members)
        leftover = request.POST.get("leftover", "house")
        per = len(pool) // len(members)
        with transaction.atomic():
            ev.ownerships.all().delete()
            rows = []
            for i, team in enumerate(pool):
                if i < per * len(members) or leftover == "spread":
                    owner = members[i % len(members)]
                else:
                    owner = None
                rows.append(TeamOwnership(event=ev, team=team, user=owner))
            TeamOwnership.objects.bulk_create(rows)
        messages.success(request, f"Dealt {len(pool)} teams to {len(members)} members.")
    elif action == "assign":
        o = get_object_or_404(TeamOwnership, pk=request.POST.get("ownership"), event=ev)
        uid = request.POST.get("user")
        o.user = User.objects.filter(pk=uid).first() if uid else None
        o.save()
        messages.success(request, f"{o.team} now starts with {o.user or 'the house'}.")
    return redirect("commish_event", ev.slug)
