from django import forms

from .models import Event, SquaresBoard

PRESETS = [
    ("confidence", "NFL confidence league (weekly, confidence points)"),
    ("bowls", "Bowl pick'em (one slate of CFB bowl games)"),
    ("pickem", "Custom pick'em"),
    ("squares", "Score squares (Super Bowl, CFP title, ...)"),
    ("takeover", "March Madness ATS takeover pool"),
]


class EventCreateForm(forms.ModelForm):
    preset = forms.ChoiceField(choices=PRESETS)

    class Meta:
        model = Event
        fields = ["name", "season", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def save(self, commit=True):
        ev = super().save(commit=False)
        preset = self.cleaned_data["preset"]
        if preset == "confidence":
            ev.kind, ev.sport, ev.use_confidence, ev.against_spread, ev.use_tiebreaker = "pickem", "nfl", True, False, True
        elif preset == "bowls":
            ev.kind, ev.sport, ev.use_confidence, ev.against_spread, ev.use_tiebreaker = "pickem", "cfb", True, False, True
        elif preset == "pickem":
            ev.kind = "pickem"
        elif preset == "squares":
            ev.kind, ev.use_confidence, ev.use_tiebreaker = "squares", False, False
        elif preset == "takeover":
            ev.kind, ev.sport, ev.use_confidence, ev.against_spread, ev.use_tiebreaker = "takeover", "ncaab", False, True, False
        if commit:
            ev.save()
        return ev


class EventSettingsForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["name", "sport", "season", "description", "is_active", "use_confidence", "against_spread",
                  "use_tiebreaker"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class BoardForm(forms.ModelForm):
    prize_q1 = forms.CharField(required=False, label="Q1 prize")
    prize_q2 = forms.CharField(required=False, label="Halftime prize")
    prize_q3 = forms.CharField(required=False, label="Q3 prize")
    prize_final = forms.CharField(required=False, label="Final prize")

    class Meta:
        model = SquaresBoard
        fields = ["rows_side", "max_per_user", "is_open"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        prizes = self.instance.prizes or {}
        for k in ("q1", "q2", "q3", "final"):
            self.fields[f"prize_{k}"].initial = prizes.get(k, "")

    def save(self, commit=True):
        board = super().save(commit=False)
        board.prizes = {k: self.cleaned_data.get(f"prize_{k}", "") for k in ("q1", "q2", "q3", "final")}
        if commit:
            board.save()
        return board


SEASON_TYPE_CHOICES = [(2, "Regular season"), (3, "Postseason"), (1, "Preseason")]


class ScoreboardQueryForm(forms.Form):
    sport = forms.ChoiceField(choices=[("nfl", "NFL"), ("cfb", "College Football")])
    season = forms.IntegerField(min_value=2000, max_value=2100)
    season_type = forms.TypedChoiceField(choices=SEASON_TYPE_CHOICES, coerce=int)
    week = forms.IntegerField(min_value=1, max_value=25, required=False,
                              help_text="Leave blank for all CFB postseason (bowls). NFL Super Bowl = postseason week 5.")
