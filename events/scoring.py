"""Pure-ish scoring logic for every game type. Data sets are tiny, so this all runs in Python."""
from dataclasses import dataclass, field

from .models import Pick, Tiebreaker


# ---------------------------------------------------------------- pick'em
def grade(event, game, side):
    """'win', 'loss', 'push', or None if the game isn't final."""
    result = game.winner(against_spread=event.against_spread)
    if result is None:
        return None
    if result == "push":
        return "push"
    return "win" if result == side else "loss"


def pick_value(event, pick):
    return (pick.confidence or 0) if event.use_confidence else 1


@dataclass
class Row:
    user: object
    label: str
    points: int = 0
    wins: int = 0
    losses: int = 0
    pushes: int = 0
    pending: int = 0
    possible: int = 0  # max still attainable
    tiebreaker: int | None = None
    tb_diff: int | None = None
    picks: dict = field(default_factory=dict)  # game_id -> Pick
    rank: int = 0
    slate_points: dict = field(default_factory=dict)  # slate_id -> points (season view)
    slate_wins: int = 0

    @property
    def pct(self):
        decided = self.wins + self.losses
        return round(100 * self.wins / decided) if decided else None


def slate_table(slate, memberships):
    event = slate.event
    games = list(slate.ordered_games())
    picks = Pick.objects.filter(slate=slate).select_related("game")
    by_user = {}
    for p in picks:
        by_user.setdefault(p.user_id, {})[p.game_id] = p
    tbs = dict(Tiebreaker.objects.filter(slate=slate).values_list("user_id", "total_points"))
    tb_game = slate.get_tiebreaker_game() if event.use_tiebreaker else None
    tb_actual = tb_game.total_points if tb_game and tb_game.is_final else None

    rows = []
    for m in memberships:
        row = Row(user=m.user, label=m.label, picks=by_user.get(m.user_id, {}), tiebreaker=tbs.get(m.user_id))
        for g in games:
            p = row.picks.get(g.id)
            if not p:
                if not g.is_final:
                    row.pending += 1
                continue
            val = pick_value(event, p)
            result = grade(event, g, p.side)
            if result == "win":
                row.wins += 1
                row.points += val
            elif result == "loss":
                row.losses += 1
            elif result == "push":
                row.pushes += 1
            else:
                row.pending += 1
                row.possible += val
        row.possible += row.points
        if tb_actual is not None and row.tiebreaker is not None:
            row.tb_diff = abs(row.tiebreaker - tb_actual)
        rows.append(row)
    rank_rows(rows)
    return games, rows


def _sort_key(row):
    return (-row.points, row.tb_diff if row.tb_diff is not None else 10_000, -row.wins, row.label.lower())


def rank_rows(rows, key=_sort_key):
    rows.sort(key=key)
    prev, rank = None, 0
    for i, row in enumerate(rows, start=1):
        k = (row.points, row.tb_diff)
        if k != prev:
            rank = i
            prev = k
        row.rank = rank


def season_table(event, memberships):
    slates = list(event.slates.all())
    totals = {m.user_id: Row(user=m.user, label=m.label) for m in memberships}
    for slate in slates:
        _, rows = slate_table(slate, memberships)
        complete = slate.is_complete()
        for r in rows:
            t = totals[r.user.id]
            t.points += r.points
            t.wins += r.wins
            t.losses += r.losses
            t.pushes += r.pushes
            t.pending += r.pending
            t.slate_points[slate.id] = r.points
            if complete and r.rank == 1 and rows and rows[0].points > 0:
                t.slate_wins += 1
    out = list(totals.values())
    rank_rows(out, key=lambda r: (-r.points, -r.slate_wins, -r.wins, r.label.lower()))
    return slates, out


# ---------------------------------------------------------------- squares
SQUARE_PERIODS = [("q1", "1st quarter", 1), ("q2", "Halftime", 2), ("q3", "3rd quarter", 3), ("final", "Final", None)]


def _period_done(game, period):
    if game.completed:
        return True
    if game.period > period:
        return True
    detail = (game.status_detail or "").lower()
    return game.period == period and ("end of" in detail or (period == 2 and "half" in detail))


def squares_results(board):
    """Winning square per period. Each entry: key, label, prize, done, row_score, col_score, row, col."""
    game = board.game
    if not game or not board.numbers_drawn:
        return []
    out = []
    for key, label, period in SQUARE_PERIODS:
        if period is None:
            # Final square; while live this shows who's winning if the game ended now.
            done = game.is_final
            row_score = col_score = None
            if game.state != "pre":
                row_score = game.away_score if board.rows_side == "away" else game.home_score
                col_score = game.home_score if board.rows_side == "away" else game.away_score
        else:
            done = _period_done(game, period)
            if game.state == "pre" or len(game.home_lines or []) < period:
                row_score = col_score = None
            else:
                row_score = game.cumulative(board.rows_side, period)
                col_score = game.cumulative(board.cols_side, period)
        entry = {"key": key, "label": label, "prize": (board.prizes or {}).get(key, ""), "done": done,
                 "row_score": row_score, "col_score": col_score, "row": None, "col": None}
        if row_score is not None and col_score is not None:
            entry["row"] = board.row_digits.index(row_score % 10)
            entry["col"] = board.col_digits.index(col_score % 10)
        out.append(entry)
    return out


# ---------------------------------------------------------------- takeover
def takeover_replay(event):
    """Replay final tournament games in order.

    Rule: the team that covers the spread hands its owner the team that actually won.
    A push (or no line) keeps the winner with its current owner.
    Returns (owners {team_id: user|None}, alive {team_id}, log [dict], teams {team_id: Team}).
    """
    ownerships = list(event.ownerships.select_related("team", "user"))
    owners = {o.team_id: o.user for o in ownerships}
    teams = {o.team_id: o.team for o in ownerships}
    slate = event.slates.first()
    games = list(slate.ordered_games()) if slate else []
    for g in games:
        teams.setdefault(g.home_id, g.home)
        teams.setdefault(g.away_id, g.away)
        owners.setdefault(g.home_id, None)
        owners.setdefault(g.away_id, None)
    alive = set(teams)
    log = []
    for g in games:
        if not g.is_final:
            continue
        winner = g.winner(False)
        if winner not in ("home", "away"):
            continue
        ats = g.winner(True) if g.home_spread is not None else winner
        win_team = g.home if winner == "home" else g.away
        lose_team = g.away if winner == "home" else g.home
        win_owner = owners.get(win_team.id)
        new_owner = win_owner if ats == "push" else owners.get((g.home if ats == "home" else g.away).id)
        log.append({
            "game": g,
            "winner": win_team,
            "loser": lose_team,
            "covered": None if ats == "push" else (g.home if ats == "home" else g.away),
            "push": ats == "push",
            "from_owner": win_owner,
            "to_owner": new_owner,
            "takeover": (new_owner.pk if new_owner else None) != (win_owner.pk if win_owner else None),
            "loser_owner": owners.get(lose_team.id),
        })
        owners[win_team.id] = new_owner
        alive.discard(lose_team.id)
    return owners, alive, log, teams
