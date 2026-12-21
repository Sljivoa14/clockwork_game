"""
data/missions.py
----------------
The story. Missions come one after the other; each one waits for something
to happen in the game (an "event") a number of times.

MISSION fields
    title   : shown in big letters
    text    : what to do. These words are filled in for you:
              {short} your club   {group} your ultras group   {pub} your pub
              {rival} your rival club   {rival_group} its ultras
              {city} your home city
    event   : what the game has to report (see game.py: self.story_event)
    count   : how often it has to happen
    target  : what the arrow and the map point at, or None
              (fanshop, pub, office, supplier, gearshop, stadium, station)
    reward  : (respect, money)
    from    : who sends you the mission on your phone
    skip_money : (optional) if you already have this much money, the mission
              is skipped. You can still do it any time, it just isn't needed.
"""

MISSIONS = [
    {"title": "NEW IN TOWN", "from": "MUM",
     "text": "Step out of your apartment. {city} is waiting.",
     "event": "left_home", "count": 1, "target": None, "reward": (10, 0)},
    {"title": "SHOW YOUR COLORS", "from": "OLD FRIEND",
     "text": "Buy a {short} scarf at the FAN SHOP near the stadium. Press X to show or hide it.",
     "event": "buy_scarf", "count": 1, "target": "fanshop", "reward": (20, 0)},
    {"title": "THE GROUP", "from": "OLD FRIEND",
     "text": "The {group} meet at {pub}. Go and talk to their capo.",
     "event": "talk_capo", "count": 1, "target": "pub", "reward": (30, 40)},
    {"title": "HONEST MONEY", "from": "CAPO",
     "text": "Pyro and tickets cost money. Work a shift at an OFFICE.",
     "event": "office_shift", "count": 1, "target": "office", "reward": (20, 0),
     "skip_money": 100},
    {"title": "DIRTY MONEY", "from": "CAPO",
     "text": "Faster money: buy stock from the supplier in the ROOMS, then sell to people on the street 3 times.",
     "event": "sell_drugs", "count": 3, "target": "supplier", "reward": (30, 0),
     "skip_money": 100},
    {"title": "GEAR UP", "from": "CAPO",
     "text": "The {rival_group} don't fight fair. Buy something at the GEAR SHOP.",
     "event": "buy_weapon", "count": 1, "target": "gearshop", "reward": (20, 0)},
    {"title": "MATCHDAY", "from": "CAPO",
     "text": "Be at the stadium for a {short} match and lead a chant from the capo stand.",
     "event": "chant_match", "count": 1, "target": "stadium", "reward": (50, 60)},
    {"title": "THE TIFO", "from": "CAPO",
     "text": "Buy a TIFO KIT at the fan shop, make the tifo at {pub}, then raise it at a match with T.",
     "event": "deploy_tifo", "count": 1, "target": "fanshop", "reward": (80, 80)},
    {"title": "AWAY DAY", "from": "CAPO",
     "text": "We travel together. Take the bus or train to a {short} away match and be in the stadium.",
     "event": "attend_away", "count": 1, "target": "station", "reward": (80, 100)},
    {"title": "THE CLASH", "from": "CAPO",
     "text": "Before matches the rivals wait near the stadium. Bring friends and win the fight.",
     "event": "clash_win", "count": 1, "target": "stadium", "reward": (100, 100)},
    {"title": "DERBY NIGHT", "from": "CAPO",
     "text": "{short} against {rival}. Light a flare at the derby. The whole city will talk about it.",
     "event": "pyro_derby", "count": 1, "target": "stadium", "reward": (120, 150)},
    {"title": "EUROPEAN NIGHTS", "from": "CAPO",
     "text": "The cup! Fly abroad and be in the stadium when {short} plays there.",
     "event": "attend_abroad", "count": 1, "target": "station", "reward": (150, 200)},
]

FINAL_MESSAGE = ("You made it. The whole {group} knows your name now. "
                 "Keep going: every match, every away day, every tifo. "
                 "Can you become a LEGEND?")
