"""
data/missions.py
----------------
The story. Missions come one after the other; each one waits for something
to happen in the game (an "event") a number of times.

MISSION fields
    title   : shown in big letters
    from    : who sends you the mission on your phone
    text    : what to do. These words are filled in for you:
              {short} your club   {group} your ultras group, with "the"   {pub} your pub
              {rival} your rival club   {rival_group} its ultras, with "the"
              {city} your home city      {capo} the capo of your group
              {boss} your boss           {job_place} where you work
              {friend} your old friend   {rival_capo} the rivals' leader
              {rival_city} the city of your rival club
    event   : what the game has to report (see game.py: self.story_event)
    count   : how often it has to happen
    target  : what the arrow and the map point at, or None
              (fanshop, pub, work, supplier, gearshop, stadium, station,
              rival: the rival pub if it is in this city, else the station)
    reward  : (respect, money)
    after   : (optional) what someone says when you finish it: (who, text)
    skip_money : (optional) if you already have this much money, the mission
              is skipped. You can still do it any time, it just isn't needed.
    match   : (optional) a MATCHDAY mission: it can only be done at a match
              of your club. If that match ends and you didn't do it (or you
              got arrested, or ended up in hospital that day), the mission
              FAILS and you try again at the next match:
              "any"     any match of your club
              "away"    an away match in your own country
              "abroad"  a cup match abroad
              "derby"   a derby against the rival
              "clash"   the organized fights before and after any match
"""

# The leader of every group has a name. A club gets one from this list
# (the same one every time, see story.py).
CAPO_NAMES = ["MARCO", "DRAGAN", "SVEN", "PACO", "GIANNI", "KUBA", "LUKAS", "NUNO",
              "STEFAN", "RICO", "MATTEO", "BORIS", "JORDI", "KARL", "TOMAS", "ENZO"]
FRIEND_NAME = "DANI"         # the old friend who brings you to the group

MISSIONS = [
    {"title": "NEW IN TOWN", "from": "MUM",
     "text": "Step out of your apartment. {city} is waiting. And call me sometimes!",
     "event": "left_home", "count": 1, "target": None, "reward": (10, 0)},
    {"title": "FIRST SHIFT", "from": "{boss}",
     "text": "You start at {job_place} today. Come between 07:00 and 16:00, sit down at YOUR DESK "
             "and press E. Don't be late.",
     "event": "work_shift", "count": 1, "target": "work", "reward": (15, 0),
     "after": ("{boss}", "Not bad for a first day. Come every day: people who show up every day get paid more.")},
    {"title": "SHOW YOUR COLORS", "from": "{friend}",
     "text": "Long time no see! Buy a {short} scarf at the FAN SHOP near the stadium. "
             "X shows or hides it. Careful: in the wrong streets people notice it.",
     "event": "buy_scarf", "count": 1, "target": "fanshop", "reward": (20, 0),
     "after": ("{friend}", "Looks good on you. The boys are at {pub} tonight. I told them about you.")},
    {"title": "THE GROUP", "from": "{friend}",
     "text": "{group} meet at {pub}. Go and talk to {capo}, the capo.",
     "event": "talk_capo", "count": 1, "target": "pub", "reward": (30, 40),
     "after": ("{capo}", "Three rules. We stand together. We never run. We never talk to the police. Welcome.")},
    {"title": "DIRTY MONEY", "from": "{capo}",
     "text": "Pyro and away trips cost money. Buy stock from the supplier in THE ROOMS, then sell "
             "to people in the street 3 times. Don't let a cop see you.",
     "event": "sell_drugs", "count": 3, "target": "supplier", "reward": (30, 0), "skip_money": 100,
     "after": ("{capo}", "Good. Keep your head down and your mouth shut.")},
    {"title": "GEAR UP", "from": "{capo}",
     "text": "{rival_group} don't fight fair. Buy something at the GEAR SHOP. Just in case.",
     "event": "buy_weapon", "count": 1, "target": "gearshop", "reward": (20, 0)},
    {"title": "MATCHDAY", "from": "{capo}",
     "text": "Next {short} match: be in the stadium and lead a chant from our end (E at the drum). "
             "The dates are on your phone (TAB).",
     "event": "chant_match", "count": 1, "target": "stadium", "reward": (50, 60), "match": "any",
     "after": ("{capo}", "Did you hear that? The whole end sang with you. Not bad, new face.")},
    {"title": "WRONG STREETS", "from": "{capo}",
     "text": "{rival_group} painted over our walls. Go into THEIR streets in {rival_city} "
             "and spray 2 tags on their walls. Quick, before they see you.",
     "event": "tag_rival", "count": 2, "target": "rival", "reward": (40, 0),
     "after": ("{rival_capo}", "We saw your tags. We know your face now. See you at the match.")},
    {"title": "THE TIFO", "from": "{capo}",
     "text": "Buy a TIFO KIT at the fan shop, make the tifo at {pub}, then raise it with T at a {short} match.",
     "event": "deploy_tifo", "count": 1, "target": "fanshop", "reward": (80, 80), "match": "any",
     "after": ("{friend}", "Did you see the photos? Your tifo is all over the internet!")},
    {"title": "AWAY DAY", "from": "{capo}",
     "text": "We travel together. Take the bus or the train (STATION) to a {short} AWAY match and be "
             "in the stadium at the final whistle.",
     "event": "attend_away", "count": 1, "target": "station", "reward": (80, 100), "match": "away",
     "after": ("{capo}", "Away days make a group. Now you're one of us for real.")},
    {"title": "THE CLASH", "from": "{capo}",
     "text": "Before and after the match the firms meet outside the stadium (X on the map). "
             "Bring friends and win the fight.",
     "event": "clash_win", "count": 1, "target": "stadium", "reward": (100, 100), "match": "clash",
     "after": ("{rival_capo}", "This isn't over. Wait for the derby.")},
    {"title": "DERBY NIGHT", "from": "{capo}",
     "text": "{short} against {rival}. The biggest night of the year. Light a flare (G) in the stadium at the derby.",
     "event": "pyro_derby", "count": 1, "target": "stadium", "reward": (120, 150), "match": "derby",
     "after": ("MUM", "I saw you on the news!! With a FLARE?! Call me. Now.")},
    {"title": "EUROPEAN NIGHTS", "from": "{capo}",
     "text": "The cup! Fly abroad (STATION) and be in the stadium when {short} plays there.",
     "event": "attend_abroad", "count": 1, "target": "station", "reward": (150, 200), "match": "abroad",
     "after": ("{capo}", "A new country, the same songs. I'm proud of you. The group is yours too now.")},
]

FINAL_MESSAGE = ("You made it. All of {group} know your name now, and {capo} wants you at the "
                 "front. Keep going: every match, every away day, every tifo. Can you become a LEGEND?")

# Why a matchday mission failed (game.py picks one)
FAIL_REASONS = {
    "missed": "The final whistle went without you.",
    "busted": "You spent the match in a police cell.",
    "hospital": "You spent the match in a hospital bed.",
    "clash": "The firms went home without you.",
}
