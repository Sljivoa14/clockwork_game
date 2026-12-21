"""
data/life.py
------------
Small things that make the streets feel alive: people meet a friend and
stand together, and say a few words to each other. Nothing here starts a
fight; it is just life.

CHAT lines: {short} is filled in with the speaker's club (for ultras).
"""

MEET_FRIEND_CHANCE = 0.18   # chance someone walks over to a person standing around, to talk
CHAT_RATE = 0.12            # chance per second that two people standing close start talking
CHAT_DISTANCE = 26          # pixels: how close they must stand

CHAT = {
    "civ": ["NICE DAY, ISN'T IT?", "I'M SO LATE...", "HOW'S WORK?", "DID YOU EAT?",
            "MY BOSS IS CRAZY", "SEE YOU TONIGHT?", "PRICES, MAN...", "I NEED A HOLIDAY"],
    "night": ["ONE MORE DRINK?", "I'M SO TIRED", "WHERE'S THE TAXI?", "WHAT A NIGHT"],
    "matchday": ["BIG MATCH TONIGHT!", "THE TRAFFIC WILL BE MAD", "WHO'S PLAYING?",
                 "I HAVE A TICKET!", "WE WIN 2-0, YOU'LL SEE"],
    "ultra": ["FORZA {short}!", "ANOTHER BEER?", "WHO'S DRIVING ON SUNDAY?", "OLE, OLE, OLE",
              "{short}! {short}!", "THE NEW SONG IS GOOD", "WE NEED MORE FLAGS"],
}
REPLIES = ["HA HA HA", "YEAH!", "TRUE...", "NO WAY!", "SURE", "TELL ME ABOUT IT", "EXACTLY"]
