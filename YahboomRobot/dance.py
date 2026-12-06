# Dance party: plays JAZZ_CAT on the buzzer while the LEDs flash, the OLED shouts the
# words in big letters, and the car dances in time.
# Safe start: nothing moves until you wave a hand in front of the ultrasonic sensor.
# Moves alternate direction, so the car stays roughly where it started.
# Put it on the floor with some room, and unplug USB first if the cable is short.
import time
from buzzer import Buzzer, JAZZ_CAT, parse_tune
from robot import Robot

SPEED = 45      # 0-100; dance moves are short, so this is only a little wiggle
TEMPO = 150
DANCE = True    # False = lights, sound and screen only, the wheels stay still

bot = Robot()
leds = bot.leds
notes = parse_tune(JAZZ_CAT)


def wheel(pos):
    """Colour wheel: 0-255 -> (r, g, b), kept dim so it doesn't drain the battery."""
    pos %= 256
    if pos < 85:
        r, g, b = 255 - pos * 3, pos * 3, 0
    elif pos < 170:
        pos -= 85
        r, g, b = 0, 255 - pos * 3, pos * 3
    else:
        pos -= 170
        r, g, b = pos * 3, 0, 255 - pos * 3
    return r // 5, g // 5, b // 5


def word_for(i):
    """Decide what kind of note i is: BOOM, CHA, BLAH, DOO, TA-DA, or None for a rest."""
    name, freq, beats = notes[i]
    if freq == 0:
        return None
    if i == len(notes) - 1:
        return "TA-DA"
    if freq < 400:
        return "BOOM"
    prev = notes[i - 1] if i > 0 else ("R", 0, 0)
    nxt = notes[i + 1] if i + 1 < len(notes) else ("R", 0, 0)
    if freq in (prev[1], nxt[1]):
        return "CHA"
    if beats <= 0.25 or (prev[2] <= 0.25 and freq > prev[1] > 0):
        return "BLAH"  # the bluesy slide
    return "DOO"


words = [word_for(i) for i in range(len(notes))]  # worked out before playing, to keep timing tight
state = {"shown": None, "flip": False}


def on_note(i, _notes):
    word = words[i]
    flip = state["flip"] = not state["flip"]
    m = bot.motors

    # Screen: only redraw when the word changes (redrawing takes a few tens of ms).
    if word != state["shown"] and word is not None:
        bot.oled.shout(word, scale=3 if len(word) <= 5 else 2)
        state["shown"] = word

    if word is None:                      # rest: everything pauses
        m.stop()
        leds.off()
    elif word == "BOOM":                  # purple thump, scoot forward / back
        leds.fill(50, 0, 50)
        if DANCE:
            (m.forward if flip else m.backward)(SPEED)
    elif word == "CHA":                   # alternating orange/pink, quick wiggle
        a, b = ((50, 20, 0), (50, 0, 25)) if flip else ((50, 0, 25), (50, 20, 0))
        for p in range(leds.count):
            leds.np[p] = a if p % 2 else b
        leds.np.write()
        if DANCE:
            (m.spin_left if flip else m.spin_right)(SPEED + 15)
    elif word == "BLAH":                  # cyan slide, slow swivel
        leds.fill(0, 40, 50)
        if DANCE:
            (m.spin_right if flip else m.spin_left)(SPEED - 10)
    elif word == "DOO":                   # colour follows the pitch, gentle sway
        leds.fill(*wheel(notes[i][1]))
        if DANCE:
            m.drive(SPEED, SPEED // 3) if flip else m.drive(-SPEED, -SPEED // 3)
    elif word == "TA-DA":                 # rainbow and a big spin to finish
        for p in range(leds.count):
            leds.np[p] = wheel(p * 256 // leds.count)
        leds.np.write()
        if DANCE:
            m.spin_left(SPEED + 20)


def party(move=True, wave=True):
    """move=False keeps the wheels still. wave=True waits for a hand wave before
    starting; wave=False starts right away (used by main.py, started by the remote)."""
    global DANCE
    DANCE = move
    try:
        bot.oled.shout("JAZZ", "CAT!", scale=3)
        time.sleep(1)
        if wave:
            bot.wait_for_wave("Wave hand in", "front of sensor", "to start the", "dance party!")
        bot.oled.shout("HIT IT!", scale=2)
        time.sleep_ms(600)
        Buzzer().play(JAZZ_CAT, tempo=TEMPO, on_note=on_note)
        bot.motors.stop()
        bot.oled.shout("THANKS", "Y'ALL!", scale=2)
        time.sleep(2)
    finally:
        bot.shutdown()


if __name__ == "__main__":  # mpremote run dance.py
    party(move=DANCE, wave=DANCE)
