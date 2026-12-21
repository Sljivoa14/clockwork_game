"""
sound.py
--------
Little sound effects, made by code (there are no sound files): punches,
heavy hits, blocks, parries, whooshes and the crowd.

    sound.play("punch")

If the computer has no sound card (or the SOUND option is off), play() just
does nothing, so the game never crashes because of sound.

How a sound is made: a list of numbers between -1 and 1 (the speaker
position, 22050 of them per second). A low sine wave that fades out sounds
like a thump, random numbers ("noise") sound like a hit or a hiss.
"""

import array
import math
import random

import pygame

RATE = 22050
enabled = True          # set by the SOUND option (options.py)
_ready = None           # None = not tried yet, False = no sound card
_sounds = {}
_rng = random.Random(7)


def _tone(length, freq, fade=6.0, freq_end=None, volume=1.0):
    count = int(RATE * length)
    out, phase = [], 0.0
    for i in range(count):
        t = i / count
        f = freq if freq_end is None else freq + (freq_end - freq) * t
        phase += math.tau * f / RATE
        out.append(math.sin(phase) * math.exp(-fade * t) * volume)
    return out


def _noise(length, fade=8.0, smooth=0.0, volume=1.0):
    """Random noise. smooth (0-0.95) takes the high sounds away (duller)."""
    count = int(RATE * length)
    out, last = [], 0.0
    for i in range(count):
        t = i / count
        last = last * smooth + _rng.uniform(-1, 1) * (1 - smooth)
        out.append(last * math.exp(-fade * t) * volume)
    return out


def _mix(*parts):
    length = max(len(p) for p in parts)
    return [sum(p[i] for p in parts if i < len(p)) for i in range(length)]


def _swell(samples, attack=0.3):
    """Fade in, then out (for the crowd)."""
    count = len(samples)
    return [s * min(1.0, i / (count * attack)) for i, s in enumerate(samples)]


RECIPES = {
    "punch":  lambda: _mix(_tone(0.09, 120, 9, 60, 0.9), _noise(0.05, 14, 0.5, 0.6)),
    "heavy":  lambda: _mix(_tone(0.16, 90, 6, 40, 1.0), _noise(0.1, 10, 0.6, 0.8)),
    "whack":  lambda: _mix(_tone(0.1, 200, 10, 120, 0.6), _noise(0.07, 12, 0.3, 0.9)),
    "whip":   lambda: _mix(_noise(0.06, 18, 0.0, 0.8), _tone(0.05, 900, 20, 400, 0.3)),
    "glass":  lambda: _mix(_noise(0.18, 9, 0.0, 0.7), _tone(0.2, 2400, 12, None, 0.25),
                           _tone(0.2, 3100, 14, None, 0.2)),
    "block":  lambda: _mix(_tone(0.05, 700, 25, None, 0.5), _noise(0.03, 20, 0.2, 0.4)),
    "parry":  lambda: _mix(_tone(0.35, 1760, 7, None, 0.45), _tone(0.35, 2640, 9, None, 0.3),
                           _noise(0.03, 20, 0.0, 0.4)),
    "swing":  lambda: _swell(_noise(0.12, 3, 0.8, 0.35), 0.5),
    "ko":     lambda: _mix(_tone(0.3, 110, 4, 45, 0.9), _noise(0.2, 6, 0.85, 0.7)),
    "break":  lambda: _mix(_noise(0.15, 10, 0.1, 0.8), _tone(0.1, 300, 15, 150, 0.4)),
    "crowd":  lambda: _swell(_noise(1.4, 1.5, 0.93, 1.6), 0.35),
    "flare":  lambda: _swell(_noise(0.7, 2.5, 0.2, 0.35), 0.1),
}
VOLUME = {"punch": 0.5, "heavy": 0.6, "whack": 0.5, "whip": 0.4, "glass": 0.45, "block": 0.4,
          "parry": 0.5, "swing": 0.25, "ko": 0.55, "break": 0.5, "crowd": 0.45, "flare": 0.3}


def _setup():
    global _ready
    try:
        current = pygame.mixer.get_init()
        if current and current[1] != -16:     # we make 16-bit sound
            pygame.mixer.quit()
            current = None
        if not current:
            pygame.mixer.init(RATE, -16, 1, 512)
        _ready = pygame.mixer.get_init() is not None
        if _ready:
            pygame.mixer.set_num_channels(16)
    except pygame.error:
        _ready = False


def _make(name):
    freq, _, channels = pygame.mixer.get_init()
    samples = RECIPES[name]()
    if freq != RATE:                          # the sound card wants another speed
        step = RATE / freq
        samples = [samples[int(i * step)] for i in range(int(len(samples) / step))]
    data = array.array("h")
    for value in samples:
        value = int(max(-1.0, min(1.0, value)) * 26000)
        data.extend([value] * channels)
    sound = pygame.mixer.Sound(buffer=data.tobytes())
    sound.set_volume(VOLUME.get(name, 0.5))
    return sound


def prepare():
    """Make every sound now (takes a moment), so the first punch doesn't stutter."""
    if not enabled:
        return
    if _ready is None:
        _setup()
    if not _ready:
        return
    for name in RECIPES:
        if name not in _sounds:
            try:
                _sounds[name] = _make(name)
            except (pygame.error, ValueError):
                pass


def play(name, volume=1.0):
    """Play a sound (does nothing without a sound card or with SOUND off)."""
    if not enabled:
        return
    if _ready is None:
        _setup()
    if not _ready:
        return
    try:
        if name not in _sounds:
            _sounds[name] = _make(name)
        channel = _sounds[name].play()
        if channel is not None and volume != 1.0:
            channel.set_volume(volume)
    except (pygame.error, KeyError, ValueError):
        pass
