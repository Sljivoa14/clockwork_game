"""
data/controls.py
----------------
Every key in the game, grouped. The CONTROLS page (ABOUT in the main menu,
or CONTROLS in the pause menu) shows this list. Keep it up to date when you
add a key.
"""

CONTROLS = [
    ("ON FOOT", [
        ("WASD / ARROWS", "WALK"),
        ("SHIFT", "SPRINT (USES STAMINA)"),
        ("E", "DOORS, TALK, BUY, SELL, GET IN A CAR"),
        ("X", "SHOW OR HIDE YOUR SCARF"),
        ("WALK DOWN", "LEAVE A ROOM OVER THE DOORMAT"),
    ]),
    ("FIGHTING", [
        ("SPACE / LEFT CLICK", "LIGHT ATTACK. TAP AGAIN IN TIME FOR A COMBO"),
        ("F / RIGHT CLICK", "HEAVY: A KICK, OR A POWER SWING WITH A WEAPON. BREAKS BLOCKS"),
        ("Q (HOLD)", "BLOCK HITS FROM THE FRONT"),
        ("Q (TAP IN TIME)", "PARRY: BLOCK JUST BEFORE A HIT, THE ATTACKER IS STUNNED"),
        ("C", "DODGE ROLL: NOTHING CAN HIT YOU"),
        ("1-6", "FISTS AND YOUR WEAPONS"),
        ("MOUSE", "YOU HIT TOWARD THE MOUSE POINTER"),
        ("! ABOVE A HEAD", "A BIG SWING IS COMING: DODGE, PARRY OR HIT FIRST"),
    ]),
    ("DRIVING", [
        ("WASD / ARROWS", "PRESS WHERE YOU WANT TO GO. THE CAR TURNS THERE AND DRIVES"),
        ("OPPOSITE WAY", "BRAKE, THEN REVERSE"),
        ("SPACE", "HANDBRAKE (DRIFT!)"),
        ("E", "GET OUT, OR THE GARAGE"),
    ]),
    ("WORK AND MISSIONS", [
        ("W ON THE MAP", "YOUR JOB. GO THERE BETWEEN 07:00 AND 16:00"),
        ("E AT YOUR DESK", "WORK A SHIFT (ONCE A DAY). DAYS IN A ROW PAY MORE"),
        ("YELLOW ARROW", "WHERE YOUR MISSION IS"),
        ("MATCHDAY MISSIONS", "MISS THE MATCH OR GET ARRESTED: FAILED, TRY THE NEXT ONE"),
    ]),
    ("STADIUM", [
        ("E AT THE DRUM", "LEAD A CHANT"),
        ("E AT THE FENCE", "HANG A FLAG"),
        ("T", "RAISE A TIFO"),
        ("G", "LIGHT A FLARE (ILLEGAL OUTSIDE THE STADIUM)"),
        ("H", "SMOKE BOMB IN YOUR COLORS"),
        ("NO FIGHTING", "FIGHTS HAPPEN OUTSIDE, AT THE MEETUPS"),
    ]),
    ("MAP AND MENUS", [
        ("M", "CITY MAP: ZONES AND PLACES (OR CLICK THE MINIMAP)"),
        ("TAB", "PHONE: MISSION, MATCHES, GROUPS, BAG"),
        ("ESC", "PAUSE"),
    ]),
    ("ON THE CITY MAP", [
        ("ARROWS / MOUSE", "PICK A PLACE"),
        ("ENTER / CLICK", "SET A WAYPOINT THERE"),
        ("Z", "SHOW OR HIDE THE ZONES"),
        ("+ / -  WHEEL", "ZOOM IN AND OUT"),
        ("M / ESC", "CLOSE THE MAP"),
    ]),
    ("POLICE", [
        ("STARS", "THE POLICE ARE AFTER YOU"),
        ("HIDE", "OUT OF THEIR SIGHT THE STARS FADE ONE BY ONE"),
        ("IN A CAR", "POLICE CARS CHASE YOU. SLOW DOWN AND THEY ARREST YOU"),
    ]),
]
