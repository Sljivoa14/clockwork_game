"""
story.py
--------
Keeps track of the missions in data/missions.py: which one you are on, how
far you are, and what the text says for your club.
"""

from data.clubs import CLUBS
from data.countries import CITIES
from data.missions import MISSIONS, FINAL_MESSAGE


class Story:
    def __init__(self, save):
        self.save = save

    def words(self):
        """The words that can appear in a mission text."""
        club = CLUBS[self.save["club"]]
        rival = CLUBS[club["rival"]]
        return {"short": club["short"], "group": club["group"], "rival": rival["short"],
                "rival_group": rival["group"], "pub": club["short"] + " PUB",
                "city": CITIES[self.save["home_city"]]["name"]}

    def current(self):
        index = self.save["mission"]
        return MISSIONS[index] if index < len(MISSIONS) else None

    def text(self, mission=None):
        mission = mission or self.current()
        if mission is None:
            return FINAL_MESSAGE.format(**self.words())
        return mission["text"].format(**self.words())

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
        self.save["mission"] += 1
        self.save["progress"] = 0
        return mission

    def skip(self):
        """Jump over the current mission (no reward). Returns it."""
        mission = self.current()
        if mission:
            self.save["mission"] += 1
            self.save["progress"] = 0
        return mission
