<p align="center">
  <img src="docs/title.png" width="640" alt="The title screen: Pixel City Ultras, a pixel art city at sunset">
</p>

<p align="center">
  <b>A small open world about life on the terraces.</b><br>
  Go to work, paint a tifo, follow your club across Europe, and try to stay out of a police cell.
</p>

<p align="center">
  <a href="#play-it">Play it</a> ·
  <a href="#who-are-you">Characters</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#change-the-game">Change the game</a>
</p>

---

You wake up in a small flat with a bit of money and a job you don't love. Around
the corner is your pub, and your group is already there. What you do with the
rest of the day is up to you.

There are 20 real clubs in 5 countries, each with its own ultras group and its
own streets. The city maps are made up. There are no guns, only fists, kicks and
whatever you can carry.

<p align="center">
  <img src="docs/driving.gif" width="640" alt="Driving a red sports car through Rome">
</p>

<table>
  <tr>
    <td width="50%"><img src="docs/stadium.png" alt="A packed stadium at the Rome derby"></td>
    <td width="50%"><img src="docs/street.png" alt="Outside the Dortmund pub at lunchtime"></td>
  </tr>
  <tr>
    <td align="center"><i>Derby day in Rome</i></td>
    <td align="center"><i>Lunchtime outside your pub</i></td>
  </tr>
  <tr>
    <td><img src="docs/night.png" alt="The same street at night, lit by street lamps"></td>
    <td><img src="docs/map.png" alt="The city map with fan zones and places"></td>
  </tr>
  <tr>
    <td align="center"><i>The same corner at night</i></td>
    <td align="center"><i>The city map: whose streets are whose</i></td>
  </tr>
</table>

## Play it

You need [Python](https://www.python.org/downloads/) 3.10 or newer. Then:

```
git clone https://github.com/Sljivoa14/clockwork_game.git
cd clockwork_game
pip install -r requirements.txt
python main.py
```

Pick a character, a country and a club, and you're in. Every character has their
own save, so you can keep four stories going at once.

## Who are you?

<p align="center">
  <img src="docs/characters.png" width="640" alt="The character screen with Vic, Roxy, Bruno and Juno">
</p>

| | Day job | What they're good at |
|---|---|---|
| **Vic**, the old school | warehouse | Knows every song. Chants come back faster and the end sings louder. |
| **Roxy**, the organizer | office | Paints tifos twice as fast and pays less for the kit. |
| **Bruno**, the fighter | warehouse | A retired boxer. Takes 20% less damage. |
| **Juno**, the hustler | office | Sells anything. Buyers pay 25% more and say yes more often. |

## How it works

### Making money

**The honest way.** You have one job, in one building (W on the map). Turn up
between 07:00 and 16:00, sit at your desk and press E. You get one shift a day,
and every day in a row pays 5% more, up to 30%.

**The other way.** Buy stock from the supplier in the Rooms and sell it on the
street. It pays better, but every sale draws attention, and some buyers are
undercover cops.

### Matchday

There's a league match every other day and a cup night abroad every fourth day.
Kickoff is at 18:00. Buy a ticket, lead a chant at the drum, hang your flag, raise
the tifo you made at the pub. A loud end really does help your team score.

Nobody fights inside the stadium. Before kickoff and after the final whistle, the
two firms meet outside (X on the map). Bring friends from your pub.

### The streets

Most of the time the city is calm. People go to work, stop to chat and wait at
the lights. But every group has its own zone, and if you walk through the wrong
one in your scarf, somebody will notice. Press X to hide it.

At night a rival firm may come into *your* streets. Hold them off and the whole
group respects you for it.

### Cars

Point where you want to go and the car goes there. If it's facing left, LEFT is
the gas. Press UP and it turns up the street. Press the opposite way to brake,
and keep holding to reverse.

The car slows down for sharp corners by itself, but it can't do magic: in a sports
car at full speed, turn early. Hold SPACE if you'd rather slide.

You can steal cars, sell them, or keep one at the garage.

### The police

They leave you alone until a cop sees something, or a witness calls. More stars
means more cops. Get out of sight and the stars fade one by one.

### The story

There are 13 missions, sent by the people in your life: your mum, your boss, your
old friend Dani and the capo of your group. Some can only be done at a match. If you
miss it, or spend it in a cell or a hospital bed, you try again at the next one.

## Controls

| Key | On foot | In a car |
|---|---|---|
| **WASD** / arrows | walk | drive that way (opposite way: brake, then reverse) |
| **SHIFT** | sprint | |
| **SPACE** / left click | light attack, tap again for a combo | handbrake |
| **F** / right click | heavy attack, breaks blocks | |
| **Q** | hold to block, tap just before a hit to parry | |
| **C** | dodge roll | |
| **1** to **6** | switch weapon | |
| **E** | doors, cars, talk, buy, sell, work | get out, garage |
| **X** | show or hide your scarf | |
| **T** / **G** / **H** | tifo / flare / smoke bomb | |
| **M** | city map | city map |
| **TAB** | phone: missions, matches, groups, your bag | phone |
| **ESC** | pause, save and quit | pause |

If a red **!** pops up over someone's head, a big swing is coming. Dodge it, parry
it, or hit them first.

You can find this list in the game too, under ABOUT or in the pause menu.

## Change the game

It's written in Python with [Pygame](https://www.pygame.org/), and you don't have to
touch the game code to change most things. Prices, weapons, clubs, missions and
police rules all live in `data/`, and speeds and times are in `settings.py`.

Every picture is pixel art drawn by code. The characters are even written as text,
one letter per pixel. After changing how something looks, run:

```
python assets_gen.py
```

<details>
<summary><b>What you can change in <code>data/</code></b></summary>
<br>

| File | What's in it |
|---|---|
| `clubs.py`, `countries.py` | clubs, groups, colors, rivals, cities, travel |
| `missions.py` | the missions, who sends them, why a mission failed |
| `economy.py` | prices, the two jobs, the bonus for days in a row |
| `weapons.py` | weapons, combos, heavy attacks, parry and block timing |
| `factions.py` | which groups are friends, how rare street fights are |
| `territory.py` | zone size, map letters, meetups, raids |
| `police.py` | stars for every crime, how far cops see, chases |
| `stadium.py` | the stands, how full the end is, chants, pyro |
| `life.py` | people meeting friends and chatting in the street |
| `controls.py` | the list on the CONTROLS page |

</details>

<details>
<summary><b>Adding a country, a city or a club</b></summary>
<br>

1. In `data/countries.py`, add the country to `COUNTRIES` and `COUNTRY_ORDER`, and its
   cities to `CITIES`. A city has one club, or two that split it into a west and an
   east side. Every league needs exactly 4 clubs.
2. In `data/clubs.py`, add the clubs: name, colors, group, strength and rival.
3. Run `python assets_gen.py` once to draw the new ultras.

</details>

<details>
<summary><b>What every file does</b></summary>
<br>

| File | What it does |
|---|---|
| **The game** | |
| `main.py` | starts the game, switches between menus and game |
| `game.py` | one story: ties everything together |
| `story.py`, `league.py` | the missions; the clock, matches and league table |
| `savegame.py`, `options.py` | saves and settings |
| `settings.py` | speeds, times, ranges, colors |
| **The city** | |
| `citygen.py`, `world.py` | the plan of each city; its tiles, roads and buildings |
| `interior.py`, `stadium.py` | the rooms; the stadium on matchday |
| `population.py` | people and traffic around you, fan zones, raids, crowds |
| `traffic.py`, `vehicle.py` | traffic lights and drivers; how cars drive and crash |
| `lighting.py` | day and night |
| **The people** | |
| `characters.py` | who you can play as, and what everybody looks like |
| `actor.py`, `player.py`, `npc.py`, `cop.py` | how everybody moves; you, the locals, the police |
| `combat.py`, `factions.py` | the rules of a fight; who fights whom |
| `crime.py` | stars, witnesses, chases, arrests |
| **On the screen** | |
| `menu.py`, `ui.py`, `phone.py`, `citymap.py` | menus, HUD, phone, map |
| `minigames.py` | the work shift |
| `display.py`, `effects.py`, `skyline.py` | the window, sparks and smoke, the menu background |
| `pixelfont.py`, `sprites.py`, `sound.py` | font, images, sounds made by code |
| `assets_gen.py`, `assets_rooms.py`, `assets_city.py` | draw all the pixel art |

</details>

---

<p align="center">
  Made by <a href="https://github.com/Sljivoa14">Sljivoa14</a>. Still growing.
</p>
