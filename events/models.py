from datetime import date

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from games.models import SPORT_CHOICES, Game, Team

User = settings.AUTH_USER_MODEL


def current_year():
    return date.today().year


class Event(models.Model):
    PICKEM = "pickem"
    SQUARES = "squares"
    TAKEOVER = "takeover"
    KIND_CHOICES = [
        (PICKEM, "Pick'em"),
        (SQUARES, "Score squares"),
        (TAKEOVER, "ATS takeover pool"),
    ]

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=110, unique=True, blank=True)
    kind = models.CharField(max_length=12, choices=KIND_CHOICES, default=PICKEM)
    sport = models.CharField(max_length=8, choices=SPORT_CHOICES, default="nfl")
    season = models.PositiveIntegerField(default=current_year)
    description = models.TextField(blank=True, help_text="Rules, buy-in, payouts. Shown to members.")
    is_active = models.BooleanField(default=True, help_text="Inactive events stop syncing and are archived")

    # Pick'em options
    use_confidence = models.BooleanField(default=True, help_text="Rank each pick with confidence points")
    against_spread = models.BooleanField(default=False, help_text="Grade picks against the spread")
    use_tiebreaker = models.BooleanField(default=True, help_text="Guess total points of the tiebreaker game")

    created_at = models.DateTimeField(auto_now_add=True)
    members = models.ManyToManyField(User, through="Membership", related_name="events")

    class Meta:
        ordering = ["-is_active", "-season", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.name}-{self.season}")[:100] or "event"
            slug, n = base, 2
            while Event.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("event", args=[self.slug])

    @property
    def kind_icon(self):
        return {"pickem": "list", "squares": "grid", "takeover": "bracket"}[self.kind]

    def is_member(self, user):
        return user.is_authenticated and (user.is_staff or self.memberships.filter(user=user).exists())

    # Takeover helpers
    def tournament_start(self):
        return date(self.season, 3, 14)

    def tournament_end(self):
        return date(self.season, 4, 10)

    def main_slate(self):
        slate, _ = Slate.objects.get_or_create(event=self, order=0, defaults={"name": "Tournament"})
        return slate


class Membership(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    team_name = models.CharField(max_length=60, blank=True)
    paid = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("event", "user")]
        ordering = ["user__display_name"]

    def __str__(self):
        return f"{self.user} in {self.event}"

    @property
    def label(self):
        return self.team_name or self.user.display_name


class Slate(models.Model):
    """A set of games picked together: an NFL week, the bowl season, a tournament."""

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="slates")
    name = models.CharField(max_length=60)
    order = models.PositiveIntegerField(default=0)
    games = models.ManyToManyField(Game, related_name="slates", blank=True)
    tiebreaker_game = models.ForeignKey(Game, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                        help_text="Defaults to the last game of the slate")

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.event} - {self.name}"

    def ordered_games(self):
        return self.games.select_related("home", "away").order_by("kickoff", "id")

    def get_tiebreaker_game(self):
        if self.tiebreaker_game_id:
            return self.tiebreaker_game
        return self.games.order_by("-kickoff", "-id").first()

    @property
    def first_kickoff(self):
        g = self.games.order_by("kickoff").first()
        return g.kickoff if g else None

    @property
    def last_kickoff(self):
        g = self.games.order_by("-kickoff").first()
        return g.kickoff if g else None

    def is_complete(self):
        return self.games.exists() and not self.games.filter(completed=False).exists()


class Pick(models.Model):
    slate = models.ForeignKey(Slate, on_delete=models.CASCADE, related_name="picks")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="picks")
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="picks")
    side = models.CharField(max_length=4, choices=[("home", "Home"), ("away", "Away")])
    confidence = models.PositiveSmallIntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("slate", "user", "game")]

    def __str__(self):
        return f"{self.user}: {self.game} -> {self.side} ({self.confidence})"


class Tiebreaker(models.Model):
    slate = models.ForeignKey(Slate, on_delete=models.CASCADE, related_name="tiebreakers")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    total_points = models.PositiveSmallIntegerField()

    class Meta:
        unique_together = [("slate", "user")]


def default_prizes():
    return {"q1": "", "q2": "", "q3": "", "final": ""}


class SquaresBoard(models.Model):
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name="board")
    game = models.ForeignKey(Game, null=True, blank=True, on_delete=models.SET_NULL, related_name="squares_boards")
    rows_side = models.CharField(max_length=4, default="away", choices=[("home", "Home"), ("away", "Away")],
                                 help_text="Which team's score runs down the rows")
    row_digits = models.JSONField(default=list, blank=True)
    col_digits = models.JSONField(default=list, blank=True)
    max_per_user = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Blank = no limit")
    is_open = models.BooleanField(default=True, help_text="Members can claim / release squares")
    prizes = models.JSONField(default=default_prizes, blank=True)

    def __str__(self):
        return f"Board for {self.event}"

    @property
    def cols_side(self):
        return "home" if self.rows_side == "away" else "away"

    @property
    def numbers_drawn(self):
        return len(self.row_digits) == 10 and len(self.col_digits) == 10

    def ensure_squares(self):
        if self.squares.count() < 100:
            existing = set(self.squares.values_list("row", "col"))
            Square.objects.bulk_create(
                [Square(board=self, row=r, col=c) for r in range(10) for c in range(10) if (r, c) not in existing]
            )


class Square(models.Model):
    board = models.ForeignKey(SquaresBoard, on_delete=models.CASCADE, related_name="squares")
    row = models.PositiveSmallIntegerField()
    col = models.PositiveSmallIntegerField()
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="squares")
    claimed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [("board", "row", "col")]
        ordering = ["row", "col"]


class TeamOwnership(models.Model):
    """Initial team assignment in a takeover pool. Current owners are derived from results."""

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="ownerships")
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        unique_together = [("event", "team")]


class SiteState(models.Model):
    key = models.CharField(max_length=50, unique=True)
    value = models.TextField(blank=True)

    @classmethod
    def get(cls, key, default=None):
        obj = cls.objects.filter(key=key).first()
        return obj.value if obj else default

    @classmethod
    def set(cls, key, value):
        cls.objects.update_or_create(key=key, defaults={"value": value})

    @classmethod
    def last_sync(cls):
        raw = cls.get("last_sync")
        if not raw:
            return None
        from datetime import datetime
        try:
            return datetime.fromisoformat(raw)
        except ValueError:
            return None
