from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from games.espn import parse_event
from games.models import Game, Team

from .models import Event, Membership, Pick, Slate, SquaresBoard, TeamOwnership
from .picks import save_picks
from .scoring import season_table, slate_table, squares_results, takeover_replay


def team(abbr, sport="nfl"):
    return Team.objects.create(sport=sport, espn_id=abbr, abbreviation=abbr, name=f"{abbr} team")


def game(home, away, kickoff, **kw):
    return Game.objects.create(sport=kw.pop("sport", "nfl"), season=2026, season_type=kw.pop("season_type", 2),
                               week=kw.pop("week", 9), home=home, away=away, kickoff=kickoff, **kw)


def final(g, home, away, lines_home=None, lines_away=None):
    g.state, g.completed, g.home_score, g.away_score = "post", True, home, away
    g.home_lines, g.away_lines = lines_home or [], lines_away or []
    g.save()
    return g


class Base(TestCase):
    def setUp(self):
        now = timezone.now()
        self.bram = User.objects.create_user("bram@example.com", "pw-Bram-123", display_name="Bram")
        self.thaddeus = User.objects.create_user("thaddeus@example.com", "pw-Thaddeus-12345", display_name="Thaddeus")
        self.ev = Event.objects.create(name="Lantern League", kind="pickem", season=2026)
        Membership.objects.create(event=self.ev, user=self.bram)
        Membership.objects.create(event=self.ev, user=self.thaddeus)
        self.slate = Slate.objects.create(event=self.ev, name="Week 9")
        a, b, c, d, e, f = (team(x) for x in "ABCDEF")
        self.past = game(a, b, now - timedelta(hours=3))  # locked
        self.g1 = game(c, d, now + timedelta(days=1))
        self.g2 = game(e, f, now + timedelta(days=1, hours=3))
        self.slate.games.add(self.past, self.g1, self.g2)


class PickRules(Base):
    def test_save_and_swap_validation(self):
        errors = save_picks(self.slate, self.bram, {
            f"side_{self.g1.id}": "home", f"conf_{self.g1.id}": "3",
            f"side_{self.g2.id}": "away", f"conf_{self.g2.id}": "3",
        })
        self.assertTrue(any("more than one game" in e for e in errors))
        self.assertEqual(Pick.objects.count(), 0)

        errors = save_picks(self.slate, self.bram, {
            f"side_{self.g1.id}": "home", f"conf_{self.g1.id}": "3",
            f"side_{self.g2.id}": "away", f"conf_{self.g2.id}": "2",
        })
        self.assertEqual(errors, [])
        self.assertEqual(Pick.objects.filter(user=self.bram).count(), 2)

    def test_locked_game_cannot_change_and_blocks_its_points(self):
        Pick.objects.create(slate=self.slate, user=self.bram, game=self.past, side="home", confidence=3)
        errors = save_picks(self.slate, self.bram, {
            f"side_{self.past.id}": "away", f"conf_{self.past.id}": "1",
            f"side_{self.g1.id}": "home", f"conf_{self.g1.id}": "3",
        })
        self.assertTrue(any("3 points" in e for e in errors))
        save_picks(self.slate, self.bram, {f"side_{self.g1.id}": "home", f"conf_{self.g1.id}": "2"})
        locked = Pick.objects.get(user=self.bram, game=self.past)
        self.assertEqual((locked.side, locked.confidence), ("home", 3))

    def test_out_of_range_and_missing_points(self):
        errs = save_picks(self.slate, self.bram, {f"side_{self.g1.id}": "home", f"conf_{self.g1.id}": "9"})
        self.assertTrue(errs)
        errs = save_picks(self.slate, self.bram, {f"side_{self.g1.id}": "home"})
        self.assertTrue(any("confidence" in e for e in errs))


class Scoring(Base):
    def test_confidence_points_and_rank(self):
        Pick.objects.create(slate=self.slate, user=self.bram, game=self.past, side="home", confidence=3)
        Pick.objects.create(slate=self.slate, user=self.thaddeus, game=self.past, side="away", confidence=2)
        final(self.past, 24, 17)
        members = list(self.ev.memberships.select_related("user"))
        _, rows = slate_table(self.slate, members)
        self.assertEqual(rows[0].user, self.bram)
        self.assertEqual(rows[0].points, 3)
        self.assertEqual(rows[1].points, 0)
        _, season = season_table(self.ev, members)
        self.assertEqual(season[0].points, 3)

    def test_against_the_spread(self):
        self.ev.against_spread = True
        self.ev.save()
        self.past.home_spread = Decimal("-10.5")
        final(self.past, 24, 17)  # home won by 7, didn't cover -10.5
        self.assertEqual(self.past.winner(against_spread=True), "away")
        Pick.objects.create(slate=self.slate, user=self.thaddeus, game=self.past, side="away", confidence=3)
        _, rows = slate_table(self.slate, list(self.ev.memberships.select_related("user")))
        self.assertEqual(rows[0].user, self.thaddeus)

    def test_picks_hidden_until_kickoff(self):
        Pick.objects.create(slate=self.slate, user=self.thaddeus, game=self.g1, side="home", confidence=3)
        self.client.force_login(self.bram)
        r = self.client.get(reverse("slate_grid", args=[self.ev.slug, self.slate.pk]))
        self.assertContains(r, "Hidden until kickoff")


class Squares(TestCase):
    def test_quarter_winners(self):
        ev = Event.objects.create(name="SB squares", kind="squares", season=2026)
        h, a = team("KC"), team("PHI")
        g = final(game(h, a, timezone.now() - timedelta(hours=4)), 27, 24, [7, 10, 3, 7], [3, 14, 0, 7])
        board = SquaresBoard.objects.create(event=ev, game=g, rows_side="away",
                                            row_digits=list(range(10)), col_digits=list(range(9, -1, -1)))
        res = {r["key"]: r for r in squares_results(board)}
        # Q1: away 3, home 7 -> row index of 3, col index of 7 (reversed digits => 2)
        self.assertEqual((res["q1"]["row"], res["q1"]["col"]), (3, 2))
        self.assertEqual((res["q2"]["row_score"], res["q2"]["col_score"]), (17, 17))
        self.assertEqual((res["final"]["row"], res["final"]["col"]), (4, 2))
        self.assertTrue(all(r["done"] for r in res.values()))


class Takeover(TestCase):
    def test_cover_steals_the_winner(self):
        u1 = User.objects.create_user("u1@x.com", "x", display_name="One")
        u2 = User.objects.create_user("u2@x.com", "x", display_name="Two")
        ev = Event.objects.create(name="MM", kind="takeover", sport="ncaab", season=2026, against_spread=True)
        fav, dog = team("DUKE", "ncaab"), team("VCU", "ncaab")
        TeamOwnership.objects.create(event=ev, team=fav, user=u1)
        TeamOwnership.objects.create(event=ev, team=dog, user=u2)
        g = game(fav, dog, timezone.now() - timedelta(hours=3), sport="ncaab", week=1, home_spread=Decimal("-12.5"))
        ev.main_slate().games.add(g)
        final(g, 70, 62)  # Duke wins by 8, VCU covers +12.5
        owners, alive, log, _ = takeover_replay(ev)
        self.assertEqual(owners[fav.id], u2)
        self.assertNotIn(dog.id, alive)
        self.assertTrue(log[0]["takeover"])


class EspnParse(TestCase):
    def test_parse_spread_and_lines(self):
        ev = {"id": "1", "date": "2026-11-08T18:00Z", "season": {"year": 2026, "type": 2}, "week": {"number": 9},
              "competitions": [{
                  "date": "2026-11-08T18:00Z", "neutralSite": False,
                  "notes": [{"headline": "Rose Bowl"}],
                  "status": {"period": 2, "displayClock": "3:10",
                             "type": {"state": "in", "completed": False, "shortDetail": "3:10 - 2nd"}},
                  "competitors": [
                      {"homeAway": "home", "score": "10", "linescores": [{"value": 7}, {"value": 3}],
                       "curatedRank": {"current": 4}, "team": {"id": "1", "abbreviation": "ATL"}},
                      {"homeAway": "away", "score": "3", "linescores": [{"value": 3}, {"value": 0}],
                       "curatedRank": {"current": 99}, "team": {"id": "4", "abbreviation": "CIN"}},
                  ],
                  "odds": [{"details": "CIN -3", "spread": 3.0, "overUnder": 52.5,
                            "homeTeamOdds": {"favorite": False}, "awayTeamOdds": {"favorite": True}}],
              }]}
        d = parse_event("nfl", ev)
        self.assertEqual(d["home_spread"], Decimal("3.0"))
        self.assertEqual(d["home_lines"], [7, 3])
        self.assertEqual(d["home_rank"], 4)
        self.assertIsNone(d["away_rank"])
        self.assertEqual(d["title"], "Rose Bowl")


class AuthFlows(TestCase):
    def test_register_login_reset(self):
        r = self.client.post(reverse("register"), {"display_name": "Percival", "email": "Percival@Example.com",
                                                   "timezone": "America/New_York", "password1": "gridiron-Glory-9",
                                                   "password2": "gridiron-Glory-9"})
        self.assertRedirects(r, reverse("home"))
        self.assertTrue(User.objects.filter(email="percival@example.com").exists())
        self.client.logout()
        r = self.client.post(reverse("login"), {"username": "PERCIVAL@example.com", "password": "gridiron-Glory-9"})
        self.assertRedirects(r, reverse("home"))
        self.client.logout()
        self.client.post(reverse("password_reset"), {"email": "percival@example.com"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/accounts/reset/", mail.outbox[0].body)

    def test_invite_sends_set_password_link(self):
        admin = User.objects.create_superuser("boss@example.com", "boss-Pass-123", display_name="Boss")
        self.client.force_login(admin)
        self.client.post(reverse("commish_users"), {"display_name": "Zora", "email": "zora@example.com",
                                                    "timezone": "America/Chicago"})
        zora = User.objects.get(email="zora@example.com")
        self.assertFalse(zora.has_usable_password())
        self.assertIn("/accounts/reset/", mail.outbox[0].body)

    def test_non_member_cannot_see_event(self):
        u = User.objects.create_user("x@example.com", "pw-X-123456", display_name="X")
        ev = Event.objects.create(name="Private", kind="pickem")
        self.client.force_login(u)
        self.assertEqual(self.client.get(ev.get_absolute_url()).status_code, 404)


class PagesRender(Base):
    def test_member_pages(self):
        self.client.force_login(self.bram)
        for url in [reverse("home"), reverse("slate", args=[self.ev.slug, self.slate.pk]),
                    reverse("slate_grid", args=[self.ev.slug, self.slate.pk]), reverse("standings", args=[self.ev.slug])]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_commish_pages(self):
        admin = User.objects.create_superuser("boss@example.com", "boss-Pass-123", display_name="Boss")
        self.client.force_login(admin)
        for url in [reverse("commish"), reverse("commish_users"), reverse("commish_event_create"),
                    reverse("commish_event", args=[self.ev.slug])]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.client.force_login(self.bram)
        self.assertEqual(self.client.get(reverse("commish")).status_code, 302)

    @mock.patch("events.browns.load")
    def test_browns_page_is_public(self, load):
        load.return_value = {"record": "5-3", "logo": "", "games": [
            {"id": "1", "when": timezone.now() + timedelta(days=2), "home": False, "opp": "New Orleans Saints",
             "opp_abbr": "NO", "opp_logo": "", "state": "pre", "detail": "", "us": None, "them": None, "won": None,
             "week": 10, "stype": 2, "season": 2026, "spread": -2.5}]}
        r = self.client.get(reverse("browns"))
        self.assertContains(r, "No.")
        self.assertContains(r, "Something is wrong")
