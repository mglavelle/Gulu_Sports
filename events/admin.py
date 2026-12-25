from django.contrib import admin

from .models import Event, Membership, Pick, SiteState, Slate, Square, SquaresBoard, TeamOwnership, Tiebreaker


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    autocomplete_fields = ["user"]


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "sport", "season", "is_active"]
    list_filter = ["kind", "sport", "season", "is_active"]
    inlines = [MembershipInline]


@admin.register(Slate)
class SlateAdmin(admin.ModelAdmin):
    list_display = ["name", "event", "order"]
    list_filter = ["event"]
    filter_horizontal = ["games"]


@admin.register(Pick)
class PickAdmin(admin.ModelAdmin):
    list_display = ["user", "slate", "game", "side", "confidence", "updated_at"]
    list_filter = ["slate__event", "slate"]


admin.site.register([Tiebreaker, SquaresBoard, Square, TeamOwnership, SiteState])
