from django.urls import path

from . import browns, views

urlpatterns = [
    path("", views.home, name="home"),
    path("will-the-browns-win/", browns.page, name="browns"),
    path("e/<slug:slug>/", views.event_detail, name="event"),
    path("e/<slug:slug>/standings/", views.standings, name="standings"),
    path("e/<slug:slug>/s/<int:slate_id>/", views.slate_view, name="slate"),
    path("e/<slug:slug>/s/<int:slate_id>/everyone/", views.slate_grid, name="slate_grid"),
    path("e/<slug:slug>/square/<int:row>/<int:col>/", views.square_toggle, name="square_toggle"),
]
