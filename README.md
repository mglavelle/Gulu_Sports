# Gulu Sports

A small, self-hosted site for friendly sports pools, built for a couple dozen people on an Unraid box behind a reverse proxy at **https://sports.gulu.stream**.

| Game | How it works |
| --- | --- |
| **NFL confidence league** | Pick every game each week and rank them 1–N. Each game locks at its own kickoff. Everyone's picks reveal as games lock. Weekly winners, season standings, tiebreaker on total points. |
| **Bowl pick'em** | Same engine as the confidence league, but with one slate of the CFB bowl games you choose. |
| **Score squares** | 10×10 board for the Super Bowl, CFP title, or any game. Members claim squares, the commish draws numbers, and quarter winners are calculated live. |
| **March Madness ATS takeover** | Teams get dealt out. When a team covers the spread, its owner takes over the team that won. Whoever owns the champ wins. |
| **Will The Cleveland Browns Win?** | A public page with live ESPN data and a deadpan answer. `/will-the-browns-win/` |

Schedules, live scores, quarter-by-quarter lines and spreads come from ESPN's public scoreboard feed. A background loop syncs every minute while games are live and every 15 minutes otherwise. Spreads freeze at kickoff, so ATS picks grade against the line people actually saw.

**Accounts:** email + password sign-in, open or invite-only registration, password reset by email, brute-force lockout (5 bad tries locks the account for 30 minutes), and per-user timezones. Commissioners (staff) get `/commish/` to invite people, add them to events, import games from ESPN, draw squares numbers, deal takeover teams and override spreads. The raw Django admin is at `/django-admin/`.

---

## Deploy on Unraid

### 1. Get the image

The GitHub Action in `.github/workflows/docker.yml` runs the tests and publishes `ghcr.io/mglavelle/gulu_sports:latest` on every push to `main`.

> GHCR packages start out **private**. After the first build, go to GitHub → your profile → Packages → `gulu_sports` → Package settings and set visibility to **Public**. Otherwise Unraid can't pull it without logging in.

Or build it on the server yourself: `docker compose up -d --build` with `.env` filled in.

### 2. Add the container

Copy `unraid/gulu-sports.xml` to `/boot/config/plugins/dockerMan/templates-user/` on the flash drive. Then in **Docker → Add Container**, pick `gulu-sports` from the template list and fill in:

| Variable | Value |
| --- | --- |
| `SECRET_KEY` | `python -c "import secrets;print(secrets.token_urlsafe(50))"` |
| `SITE_URL` | `https://sports.gulu.stream` |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Your commissioner login (created on first start only) |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | Gmail address and a Gmail **App Password** |
| `REGISTRATION_OPEN` | `true` for open sign-up, `false` for invite-only |

Data (one SQLite file) lives in `/mnt/user/appdata/gulu-sports`. Back it up like any other appdata. The container runs as `99:100` (nobody:users).

### 3. Reverse proxy

Point `sports.gulu.stream` at `http://<unraid-ip>:8765` the same way you do for your other apps. The proxy must send `X-Forwarded-Proto` (Nginx Proxy Manager, SWAG and Traefik all do this by default). Turn on HTTPS/force SSL at the proxy. Cookies are marked Secure because `SITE_URL` is https.

### 4. Gmail app password

Google Account → Security → 2-Step Verification (must be on) → **App passwords** → create one named "Gulu Sports" → paste the 16 characters into `EMAIL_HOST_PASSWORD`. Until it's set, outgoing emails just print to the container log, which is handy for testing.

---

## Running a season

1. **Commish → New event** → choose a template (Confidence league, Bowl pick'em, Squares, Takeover).
2. **Users → Invite** sends a set-your-password email. Then add people to the event (or tick them under Members on the event page).
3. Add games:
   - **Confidence league:** "Find games on ESPN" → NFL, Regular season, week N → *Add selected games* (makes a new "Week N" slate). Do this each week, or add a few weeks ahead.
   - **Bowls:** College Football, Postseason, leave week blank → untick the bowls you don't want.
   - **Squares:** NFL, Postseason, week 5 = Super Bowl (CFB, Postseason for the CFP title) → pick the game. When the board is full: *Draw numbers & lock*.
   - **Takeover:** after Selection Sunday, *Import bracket* → *Deal teams randomly*. Later rounds are added automatically. If ESPN is missing a line, type the home spread on the event page.

Everything else (scores, lock times, standings) updates by itself.

---

## Local development

```bash
python -m venv .venv
```
```bash
.venv/Scripts/pip install -r requirements.txt   # Windows; use .venv/bin on Linux/macOS
```
```bash
DEBUG=1 .venv/Scripts/python manage.py migrate
```
```bash
DEBUG=1 .venv/Scripts/python manage.py createsuperuser
```
```bash
DEBUG=1 .venv/Scripts/python manage.py runserver
```

Run the tests with `DEBUG=1 python manage.py test`. Refresh ESPN data on demand with `python manage.py sync_games` (`--all` includes finished games).

**Layout:** `accounts/` (email login, invites), `games/` (teams, games, ESPN client and sync loop), `events/` (events, picks, scoring, squares, takeover, commish views, Browns page), `templates/`, `static/`.

ESPN's feed is unofficial and undocumented. If it changes shape, `games/espn.py` is the only file that should need fixing, and any game can be edited by hand in `/django-admin/` (tick **manual** to stop sync from overwriting it).
