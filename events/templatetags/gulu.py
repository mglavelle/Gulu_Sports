from django import template

register = template.Library()


@register.filter
def get(d, key):
    try:
        return d.get(key)
    except AttributeError:
        return None


@register.filter
def team_of(game, side):
    return game.team(side) if game else None


@register.filter
def spread_for(game, side):
    return game.spread_label(side) if game else ""


@register.filter
def rank_for(game, side):
    return game.rank(side) if game else None


@register.filter
def score_for(game, side):
    if not game:
        return None
    return game.home_score if side == "home" else game.away_score


@register.simple_tag
def pick_result(event, game, pick):
    """CSS class for a pick: win / loss / push / '' (pending)."""
    if not pick or not game.is_final:
        return ""
    from events.scoring import grade
    return grade(event, game, pick.side) or ""


@register.filter
def initials(name):
    parts = [p for p in str(name).split() if p]
    if not parts:
        return "?"
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


@register.simple_tag
def sides():
    return ["away", "home"]


@register.filter
def times(n):
    try:
        return range(int(n))
    except (TypeError, ValueError):
        return range(0)
