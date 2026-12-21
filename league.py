"""
league.py
---------
Time and football: the clock, the match schedule, the matches themselves,
the league table and the ranking of the ultras groups.

THE SCHEDULE (for the country you live in)
    odd days      league matchday: the four clubs of the country play
                  each other (home and away), all kick off at 18:00
    days 2, 6...  cup night: your club plays a club from another country,
                  one time at home, the next time abroad
    other days    no match: time to prepare tifos and earn money

A match is decided minute by minute: each team has a small chance to score,
bigger for the better team, and bigger for YOUR team when the atmosphere in
the stadium is good. Chants, tifos and pyro make the atmosphere.
"""

import random

from data.clubs import CLUBS, clubs_of_country, country_of_club, all_clubs, is_derby
from settings import KICKOFF, MATCH_LENGTH, START_MINUTE, MINUTES_PER_SECOND

# Pairings of the four clubs of a league: three rounds, then home/away swap
ROUNDS = [((0, 1), (2, 3)), ((0, 2), (1, 3)), ((0, 3), (1, 2))]


class Clock:
    def __init__(self, day=1, minute=START_MINUTE):
        self.day = day
        self.minute = float(minute)

    def update(self, dt):
        self.advance(MINUTES_PER_SECOND * dt)

    def advance(self, minutes):
        self.minute += minutes
        while self.minute >= 24 * 60:
            self.minute -= 24 * 60
            self.day += 1

    def total(self):
        """Minutes since the story started, handy for timers."""
        return self.day * 24 * 60 + self.minute

    def text(self):
        hours, minutes = divmod(int(self.minute), 60)
        return f"{hours:02d}:{minutes:02d}"

    def sleep_until(self, hour):
        """Jump forward to the next time the clock says hour:00."""
        target = hour * 60
        if self.minute >= target:
            self.day += 1
        self.minute = float(target)


def fixtures(country, club, day):
    """Every match on this day: a list of dicts (home, away, kind)."""
    league = clubs_of_country(country)
    matches = []
    if day % 2 == 1:
        number = (day - 1) // 2 % (len(ROUNDS) * 2)
        for a, b in ROUNDS[number % len(ROUNDS)]:
            home, away = (league[a], league[b]) if number < len(ROUNDS) else (league[b], league[a])
            matches.append({"home": home, "away": away, "kind": "league"})
    elif day % 4 == 2:
        foreign = [c for c in all_clubs() if country_of_club(c) != country]
        opponent = random.Random(day * 7 + len(club)).choice(foreign)
        home, away = (club, opponent) if day % 8 == 2 else (opponent, club)
        matches.append({"home": home, "away": away, "kind": "cup"})
    for match in matches:
        match["city"] = CLUBS[match["home"]]["city"]
        match["derby"] = is_derby(match["home"], match["away"])
        match["day"] = day
    return matches


class League:
    def __init__(self, save):
        self.save = save
        self.country = save["country"]
        self.club = save["club"]
        data = save["league"]
        self.table = data["table"]          # club -> [played, won, drawn, lost, scored, against, points]
        self.results = data["results"]      # the last results, as text
        self.done_day = data.get("done_day", 0)
        self.live = None                    # today's match of your club, while it's on
        self.atmosphere = 0.0               # 0 to 100, raised by the player in the stadium

    def my_match(self, day):
        for match in fixtures(self.country, self.club, day):
            if self.club in (match["home"], match["away"]):
                return match
        return None

    def next_matches(self, day, count=5):
        found, d = [], day
        while len(found) < count and d < day + 30:
            match = self.my_match(d)
            if match:
                found.append(match)
            d += 1
        return found

    def update(self, clock, dt=0.0):
        """
        Play the matches up to the current time. Returns a list of events for
        your club's match: ("kickoff", match), ("goal", match, club),
        ("halftime", match), ("fulltime", match).
        """
        events = []
        self.atmosphere = max(0.0, self.atmosphere - 2.5 * dt)
        # Days that went by (sleeping, travelling): finish their matches
        while self.done_day < clock.day - 1 or (self.done_day < clock.day and
                                                 clock.minute >= KICKOFF + MATCH_LENGTH):
            day = self.done_day + 1
            if self.live is None or self.live["day"] != day:
                self._start(day)
            events += self._play_until(MATCH_LENGTH)
            self.done_day = day
        if self.done_day < clock.day and clock.minute >= KICKOFF:
            if self.live is None or self.live["day"] != clock.day:
                self._start(clock.day)
                if self.live and self.live["mine"]:
                    events.append(("kickoff", self.live["mine"]))
            events += self._play_until(clock.minute - KICKOFF)
        return events

    def _start(self, day):
        matches = fixtures(self.country, self.club, day)
        mine = self.my_match(day)
        self.live = {"day": day, "matches": [], "mine": None, "minute": 0}
        for match in matches:
            live = dict(match, hg=0, ag=0)
            self.live["matches"].append(live)
            if match is mine or (mine and match["home"] == mine["home"]):
                self.live["mine"] = live
        self.rng = random.Random(day * 101 + len(self.club))

    def _play_until(self, minute):
        """Simulate the live matches up to `minute` minutes after kickoff."""
        events = []
        live = self.live
        while live["minute"] < min(minute, MATCH_LENGTH):
            live["minute"] += 1
            m = live["minute"]
            if 45 < m <= 60:                    # half time
                if m == 46 and live["mine"]:
                    events.append(("halftime", live["mine"]))
                continue
            for match in live["matches"]:
                for side, club, other in (("hg", match["home"], match["away"]),
                                          ("ag", match["away"], match["home"])):
                    strength = CLUBS[club]["strength"] / CLUBS[other]["strength"]
                    chance = 0.016 * strength * (1.12 if side == "hg" else 1.0)
                    if club == self.club and match is live["mine"]:
                        chance *= 1 + self.atmosphere / 160
                    if self.rng.random() < chance:
                        match[side] += 1
                        if match is live["mine"]:
                            events.append(("goal", match, club))
        if live["minute"] >= MATCH_LENGTH and not live.get("finished"):
            live["finished"] = True
            for match in live["matches"]:
                self._record(match)
            if live["mine"]:
                events.append(("fulltime", live["mine"]))
        return events

    def _record(self, match):
        home, away, hg, ag = match["home"], match["away"], match["hg"], match["ag"]
        self.results.insert(0, f"{CLUBS[home]['short']} {hg}-{ag} {CLUBS[away]['short']}")
        del self.results[8:]
        if match["kind"] != "league":
            return
        for club, scored, against in ((home, hg, ag), (away, ag, hg)):
            row = self.table.setdefault(club, [0] * 7)
            row[0] += 1
            row[4] += scored
            row[5] += against
            if scored > against:
                row[1] += 1
                row[6] += 3
            elif scored == against:
                row[2] += 1
                row[6] += 1
            else:
                row[3] += 1

    def is_live(self, clock):
        """Your club's match today, while it is being played."""
        if self.live and self.live["day"] == clock.day and self.live["mine"] and not self.live.get("finished"):
            return self.live["mine"]
        return None

    def sorted_table(self):
        clubs = clubs_of_country(self.country)
        rows = [(club, self.table.get(club, [0] * 7)) for club in clubs]
        return sorted(rows, key=lambda r: (-r[1][6], -(r[1][4] - r[1][5]), -r[1][4]))

    def save_data(self):
        return {"table": self.table, "results": self.results, "done_day": self.done_day}


def new_league_data(country):
    return {"table": {club: [0] * 7 for club in clubs_of_country(country)}, "results": [], "done_day": 0}


def new_respect():
    """The respect every ultras group starts with."""
    return {club: int(150 + CLUBS[club]["strength"] * 150) for club in all_clubs()}
