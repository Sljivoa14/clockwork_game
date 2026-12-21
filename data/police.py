"""
data/police.py
--------------
How the police react. Cops ignore you until they see (or hear about) a
crime. Then:

    on foot  : cops chase you on foot
    in a car : police cars chase you (and ram you), cops on foot give up
    hiding   : out of their sight, the stars fade one by one. The cops go to
               the last place they saw you and search around it.

CRIMES: how many stars each crime gives, if someone sees it.
    witnesses : True = civilians who see it call the police too
                False = only a cop who sees it counts
"""

CRIMES = {
    "assault":       {"stars": 1, "witnesses": True},    # hitting a normal person
    "street_fight":  {"stars": 1, "witnesses": False},   # fighting ultras in the street
    "hit_cop":       {"stars": 3, "witnesses": True},    # straight to RIOT stars
    "dealing":       {"stars": 2, "witnesses": False},   # a cop sees you sell
    "dealing_heat":  {"stars": 1, "witnesses": True},    # too much heat: someone calls
    "pyro":          {"stars": 1, "witnesses": True},    # a flare or smoke bomb outside the stadium
    "run_over":      {"stars": 1, "witnesses": True},    # hitting a person with your car
    "crash":         {"stars": 1, "witnesses": True},    # ramming another car
    "steal_car":     {"stars": 1, "witnesses": True},
    "steal_police":  {"stars": 2, "witnesses": True},
    "break_in":      {"stars": 1, "witnesses": True},    # getting into a parked car
    "weapon":        {"stars": 1, "witnesses": False},   # a cop sees a bat or knuckles in your hand
    "graffiti":      {"stars": 1, "witnesses": True},
}
# The same crime again within this many seconds doesn't add more stars
REPEAT_TIME = 4.0

SIGHT = 150             # pixels: how far a cop sees (walls and buildings block it)
CAR_SIGHT = 220         # pixels: how far a police car sees
RADIO_RANGE = 700       # pixels: cops this close hear where you were last seen
SEARCH_RADIUS = 5       # tiles: where cops look around the last seen spot
LOSE_STAR_TIME = 8.0    # seconds out of sight to lose one star

# Pursuit
FOOT_COPS = 3           # most cops on foot after you at once (more come at 3+ stars)
CARS_PER_STAR = 1       # police cars per star while you drive (at most MAX_CARS)
MAX_CARS = 2
CAR_PURSUIT_RANGE = 130 # pixels: closer than this, a police car leaves the road to ram you
CAR_PURSUIT_SPEED = 270 # pixels per second
STOP_SPEED = 25         # if your car is slower than this, cops jump out to arrest you
