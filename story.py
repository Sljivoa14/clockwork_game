"""
story.py
--------
Keeps track of the missions in data/missions.py: which one you are on, how
far you are, and what the text says for your club and your character.

Matchday missions (with "match") can fail: see fail() and game.py
(check_matchday_mission).
"""

import zlib

from characters import get_playable
from data.clubs import CLUBS, the_group
from data.countries import CITIES
from data.economy import JOBS
from data.missions import MISSIONS, FINAL_MESSAGE, CAPO_NAMES, FRIEND_NAME


def capo_name(club):
    """Every group's capo has a name, the same one every time."""
    return CAPO_NAMES[zlib.crc32(club.encode()) % len(CAPO_NAMES)]


class Story:
    def __init__(self, save):
        self.save = save

    def words(self):
        """The words that can appear in a mission text."""
        club = CLUBS[self.save["club"]]
        rival_id = club["rival"]
        rival = CLUBS[rival_id]
        job = JOBS[get_playable(self.save["character"])["job"]]
        return {"short": club["short"], "group": the_group(self.save["club"]), "rival": rival["short"],
                "rival_group": the_group(rival_id), "pub": club["short"] + " PUB",
                "city": CITIES[self.save["home_city"]]["name"], "rival_city": CITIES[rival["city"]]["name"],
                "capo": capo_name(self.save["club"]), "rival_capo": capo_name(rival_id),
                "boss": job["boss"], "job_place": job["place"], "friend": FRIEND_NAME}

    def fill(self, text):
        return text.format(**self.words())

    def current(self):
        index = self.save["mission"]
        return MISSIONS[index] if index < len(MISSIONS) else None

    def text(self, mission=None):
        mission = mission or self.current()
        if mission is None:
            return self.fill(FINAL_MESSAGE)
        return self.fill(mission["text"])

    def sender(self, mission=None):
        mission = mission or self.current()
        return self.fill(mission["from"]) if mission else ""

    def after(self, mission):
        """(who, text) someone says when this mission is done, or None."""
        if not mission.get("after"):
            return None
        who, text = mission["after"]
        return self.fill(who), self.fill(text)

    def progress_text(self):
        mission = self.current()
        if mission and mission["count"] > 1:
            return f"{self.save['progress']}/{mission['count']}"
        return ""

    def event(self, name, amount=1):
        """Something happened. Returns the mission if that finished it."""
        mission = self.current()
        if mission is None or mission["event"] != name:
            return None
        self.save["progress"] += amount
        if self.save["progress"] < mission["count"]:
            return None
        self._next()
        return mission

    def skip(self):
        """Jump over the current mission (no reward). Returns it."""
        mission = self.current()
        if mission:
            self._next()
        return mission

    def fail(self, day):
        """A matchday mission failed: start it again from zero. You try again
        at the next match (not again today)."""
        self.save["progress"] = 0
        self.save["mission_failed_day"] = day

    def _next(self):
        self.save["mission"] += 1
        self.save["progress"] = 0
        self.save["mission_failed_day"] = -1
