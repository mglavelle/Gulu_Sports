from django.db import transaction

from .models import Pick, Tiebreaker


def save_picks(slate, user, data):
    """Validate and save a member's picks for a slate. Locked games are never changed.

    Returns a list of error strings (empty on success).
    """
    event = slate.event
    games = list(slate.ordered_games())
    n = len(games)
    existing = {p.game_id: p for p in Pick.objects.filter(slate=slate, user=user)}
    errors = []
    planned = {}  # game_id -> (side, confidence) for unlocked games

    for g in games:
        if g.is_locked:
            continue
        side = data.get(f"side_{g.id}") or ""
        raw = (data.get(f"conf_{g.id}") or "").strip()
        conf = None
        if event.use_confidence and raw:
            try:
                conf = int(raw)
            except ValueError:
                errors.append(f"{g}: confidence must be a number.")
                continue
            if not 1 <= conf <= n:
                errors.append(f"{g}: confidence must be between 1 and {n}.")
                continue
        if side not in ("home", "away"):
            if conf:
                errors.append(f"{g}: pick a team to go with {conf} points.")
            continue
        if event.use_confidence and conf is None:
            errors.append(f"{g}: give your pick a confidence value.")
            continue
        planned[g.id] = (side, conf)

    if event.use_confidence:
        used = {}
        for g in games:
            if g.is_locked:
                p = existing.get(g.id)
                if p and p.confidence:
                    used.setdefault(p.confidence, []).append(g)
            elif g.id in planned:
                used.setdefault(planned[g.id][1], []).append(g)
        for value, gs in sorted(used.items()):
            if len(gs) > 1:
                errors.append(f"{value} points is used on more than one game ({', '.join(str(x) for x in gs)}).")

    tb_value = None
    tb_game = slate.get_tiebreaker_game() if event.use_tiebreaker else None
    if tb_game and not tb_game.is_locked:
        raw = (data.get("tiebreaker") or "").strip()
        if raw:
            try:
                tb_value = int(raw)
                if not 0 <= tb_value <= 300:
                    raise ValueError
            except ValueError:
                errors.append("Tiebreaker must be a whole number of total points.")

    if errors:
        return errors

    with transaction.atomic():
        for g in games:
            if g.is_locked:
                continue
            p = existing.get(g.id)
            if g.id not in planned:
                if p:
                    p.delete()
                continue
            side, conf = planned[g.id]
            if p:
                if p.side != side or p.confidence != conf:
                    p.side, p.confidence = side, conf
                    p.save()
            else:
                Pick.objects.create(slate=slate, user=user, game=g, side=side, confidence=conf)
        if tb_game and not tb_game.is_locked:
            if tb_value is None:
                Tiebreaker.objects.filter(slate=slate, user=user).delete()
            else:
                Tiebreaker.objects.update_or_create(slate=slate, user=user, defaults={"total_points": tb_value})
    return []
