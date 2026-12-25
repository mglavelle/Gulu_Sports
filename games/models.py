from django.db import models
from django.utils import timezone

SPORT_CHOICES = [("nfl", "NFL"), ("cfb", "College Football"), ("ncaab", "NCAA Men's Basketball")]
SEASON_TYPES = [(1, "Preseason"), (2, "Regular season"), (3, "Postseason")]


class Team(models.Model):
    sport = models.CharField(max_length=8, choices=SPORT_CHOICES)
    espn_id = models.CharField(max_length=20)
    abbreviation = models.CharField(max_length=12)
    name = models.CharField(max_length=80)
    short_name = models.CharField(max_length=40, blank=True)
    logo = models.URLField(blank=True)
    color = models.CharField(max_length=8, blank=True)

    class Meta:
        unique_together = [("sport", "espn_id")]
        ordering = ["name"]

    def __str__(self):
        return self.name


class Game(models.Model):
    sport = models.CharField(max_length=8, choices=SPORT_CHOICES)
    espn_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    season = models.PositiveIntegerField()
    season_type = models.PositiveSmallIntegerField(choices=SEASON_TYPES, default=2)
    week = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=120, blank=True, help_text="Bowl / special game name")
    home = models.ForeignKey(Team, on_delete=models.PROTECT, related_name="home_games")
    away = models.ForeignKey(Team, on_delete=models.PROTECT, related_name="away_games")
    neutral_site = models.BooleanField(default=False)
    home_rank = models.PositiveSmallIntegerField(null=True, blank=True, help_text="AP rank or tournament seed")
    away_rank = models.PositiveSmallIntegerField(null=True, blank=True)
    kickoff = models.DateTimeField()

    state = models.CharField(max_length=6, default="pre", help_text="pre / in / post")
    completed = models.BooleanField(default=False)
    status_detail = models.CharField(max_length=80, blank=True)
    period = models.PositiveSmallIntegerField(default=0)
    clock = models.CharField(max_length=12, blank=True)
    home_score = models.PositiveSmallIntegerField(null=True, blank=True)
    away_score = models.PositiveSmallIntegerField(null=True, blank=True)
    home_lines = models.JSONField(default=list, blank=True, help_text="Points per period")
    away_lines = models.JSONField(default=list, blank=True)

    odds_details = models.CharField(max_length=40, blank=True)
    home_spread = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True,
                                      help_text="Negative = home favored. Frozen at kickoff.")
    over_under = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)

    manual = models.BooleanField(default=False, help_text="Admin-managed: ESPN sync won't overwrite scores")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["kickoff", "id"]

    def __str__(self):
        label = f"{self.away.abbreviation} @ {self.home.abbreviation}"
        return f"{self.title}: {label}" if self.title else label

    @property
    def is_locked(self):
        return self.state != "pre" or timezone.now() >= self.kickoff

    @property
    def is_final(self):
        return self.completed and self.home_score is not None and self.away_score is not None

    @property
    def is_live(self):
        return self.state == "in"

    def winner(self, against_spread=False):
        """'home', 'away', 'push', or None if not final."""
        if not self.is_final:
            return None
        diff = self.home_score - self.away_score
        if against_spread and self.home_spread is not None:
            diff = float(diff) + float(self.home_spread)
        if diff > 0:
            return "home"
        if diff < 0:
            return "away"
        return "push"

    def leader(self):
        if self.home_score is None or self.away_score is None or self.state == "pre":
            return None
        if self.home_score == self.away_score:
            return None
        return "home" if self.home_score > self.away_score else "away"

    def team(self, side):
        return self.home if side == "home" else self.away

    def rank(self, side):
        return self.home_rank if side == "home" else self.away_rank

    def side_of(self, team):
        if team.pk == self.home_id:
            return "home"
        if team.pk == self.away_id:
            return "away"
        return None

    def spread_label(self, side):
        """Spread from the given side's perspective, e.g. '-3.5' / '+3.5'."""
        if self.home_spread is None:
            return ""
        v = float(self.home_spread) if side == "home" else -float(self.home_spread)
        if v == 0:
            return "PK"
        return f"{v:+g}"

    def cumulative(self, side, periods):
        lines = self.home_lines if side == "home" else self.away_lines
        return int(sum(float(x or 0) for x in (lines or [])[:periods]))

    @property
    def total_points(self):
        if self.home_score is None or self.away_score is None:
            return None
        return self.home_score + self.away_score
