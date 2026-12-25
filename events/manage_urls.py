from django.urls import path

from . import manage_views as v

urlpatterns = [
    path("", v.dashboard, name="commish"),
    path("sync/", v.sync_now, name="commish_sync"),
    path("users/", v.users, name="commish_users"),
    path("users/<int:pk>/", v.user_action, name="commish_user_action"),
    path("events/new/", v.event_create, name="commish_event_create"),
    path("events/<slug:slug>/", v.event_manage, name="commish_event"),
    path("events/<slug:slug>/members/", v.members_update, name="commish_members"),
    path("events/<slug:slug>/import/", v.import_games, name="commish_import"),
    path("events/<slug:slug>/slates/<int:slate_id>/", v.slate_update, name="commish_slate"),
    path("events/<slug:slug>/games/<int:game_id>/", v.game_update, name="commish_game"),
    path("events/<slug:slug>/board/", v.board_update, name="commish_board"),
    path("events/<slug:slug>/takeover/", v.takeover_update, name="commish_takeover"),
]
