from django.contrib import admin

from .models import Game, Team


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ["name", "abbreviation", "sport"]
    list_filter = ["sport"]
    search_fields = ["name", "abbreviation"]


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ["__str__", "sport", "season", "season_type", "week", "kickoff", "state", "away_score",
                    "home_score", "home_spread", "manual"]
    list_filter = ["sport", "season", "season_type", "week", "state", "manual"]
    search_fields = ["title", "home__name", "away__name", "espn_id"]
    autocomplete_fields = ["home", "away"]
