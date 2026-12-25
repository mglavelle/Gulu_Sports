# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

A private group of about 20 friends and family, at most, with a mix of ages and comfort with technology, including some older relatives. Most people use the site on their phones, often making or fixing picks in the last minutes before kickoff, and then come back during and after games to check scores, standings and who's winning the squares.

One commissioner (the site owner) runs everything: invites people, creates events, adds members, imports games, draws squares numbers, deals takeover teams, and fixes data by hand when needed. Other members can be promoted to commissioner.

The Browns page is public, so anyone with the link may see it, not just members.

## Product Purpose

Gulu Sports is a self-hosted home for the group's season-long and one-off sports pools. It runs house formats that big pool sites don't offer, keeps scores and standings current automatically, and lets the commissioner control who plays in which event. Success: people make their picks without help, nobody argues about whether the scoring is right, and the commissioner spends minutes a week on it, not hours.

## Positioning

- **Our own rules.** House formats, not generic pool templates: a confidence league where each game locks at its own kickoff and picks stay hidden until then, bowl pick'ems with optional confidence points and against-the-spread grading, score squares, and a March Madness ATS takeover pool (whoever's team covers the spread takes over the winning team).
- **Private and ours.** Self-hosted on the owner's own server, with no ads, and only invited people (or open sign-up, if the owner turns it on). "Gulu" is the owner's brand for the friend-and-family group across their other self-hosted apps.
- **One home for every pool.** One login and one site for every season's events (NFL, college football, March Madness), instead of a different pool site for each.

## Operating Context

- Lives at https://sports.gulu.stream, alongside the owner's other apps, behind their reverse proxy on an Unraid server (one Docker container, SQLite).
- Game schedules, live scores, scores by quarter, spreads, bowl names, team logos and tournament seeds come from ESPN's free public (unofficial) scoreboard feed, synced about every minute during live games and every 15 minutes otherwise. Spreads freeze at kickoff.
- The weekly rhythm in football season: games are imported, members pick before each kickoff, results update live, and standings settle after Monday night. Bowl season, the Super Bowl or CFP title squares, and March Madness are one-off events within the year.
- Account emails (invites and password resets) are sent from a Gmail account.
- The group's previous NFL confidence league site shows what the group is used to: a scoreboard, standings, stats, history, Vegas odds and a pick deadline. Its history will **not** be brought over (decided), and Gulu Sports doesn't need to match its look.

## Capabilities and Constraints

- **Accounts:** sign in with email and password; open or invite-only registration (a setting); set-your-password invites and password reset by email; lockout after 5 failed sign-ins; each user picks their own timezone.
- **Event types:** pick'em (weekly slates or a single slate; confidence points, against the spread and a total-points tiebreaker can each be turned on or off), score squares (10×10 board, quarter, halftime and final winners, prize labels), and the ATS takeover pool. Plus the public "Will The Cleveland Browns Win?" page.
- **Visibility:** members see only events they belong to; commissioners see everything. Other members' picks are hidden until that game locks.
- **Terminology in use:** event, slate (a week or a set of bowl games), pick, confidence points, lock, tiebreaker, standings, squares, board, takeover, commish (commissioner), house (unowned teams).
- **Constraints:** under 20 users; one container; the ESPN feed can change or go missing, and the commissioner can override any game by hand. No real money is handled; payouts are just text labels and a "paid" checkbox.
- **Decided:** no history import from the old league; Gulu Sports starts fresh.
- **Undecided:** any stats pages beyond standings.

## Brand Commitments

- Name: **Gulu Sports**, part of the owner's wider "Gulu" family of apps.
- Voice: **deadpan, inside-joke humor.** Dry and playful, like the Browns page ("No." / "Something is wrong. Stay vigilant."), and trash talk is welcome. Rules, deadlines, scores and anything about locking stay perfectly clear and are never sacrificed for a joke.

## Evidence on Hand

- Real game data from ESPN, pulled in live.
- No testimonials, user counts, press or stats beyond what the app itself calculates. Don't make any up.

## Product Principles

1. **The scoring has to be beyond argument.** Lock times, hidden picks, grading against the spread and tiebreakers must be shown so plainly that nobody has to ask the commissioner.
2. **Last-minute picks on a phone must be easy.** Making or changing a pick right before kickoff on a phone is the most important task.
3. **Funny around the edges, never in the way.** The deadpan voice lives in empty states, messages and the Browns page; it never hides a rule, a deadline or a score.
4. **Commissioner work should take minutes.** ESPN brings in the data; manual overrides exist for when it doesn't.
5. **Private by default.** Only invited people see events; the Browns page is the one public page.

## Accessibility & Inclusion

Some users are older relatives who are less comfortable with technology and use phones. Text must be easy to read, tap targets big enough to hit quickly, and labels plain rather than relying on icons or color alone (for example, win/loss shouldn't be shown only by color). Times show in each user's own timezone.
