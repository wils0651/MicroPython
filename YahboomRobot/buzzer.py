# Tune player for the robot's buzzer.
# Buzzer on GP22 (confirmed by ear).
#
# Tunes are strings of space-separated notes: NAME[#|b]OCTAVE:BEATS, e.g. "C5:1 E5:0.5 R:1"
# (R = rest). BEATS defaults to 1. Tempo is in beats per minute.
import time
from machine import Pin, PWM

BUZZER_PIN = 22

_SEMITONES = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


def note_freq(name):
    """'A4' -> 440, 'C#5' -> 554. Returns 0 for a rest ('R')."""
    if name[0] == "R":
        return 0
    semis = _SEMITONES[name[0]]
    rest = name[1:]
    if rest[0] == "#":
        semis, rest = semis + 1, rest[1:]
    elif rest[0] == "b":
        semis, rest = semis - 1, rest[1:]
    semis += (int(rest) - 4) * 12
    return round(440 * 2 ** (semis / 12))


class Buzzer:
    def __init__(self, pin=BUZZER_PIN, volume=100):
        self.pin = pin
        self.volume = volume  # 0-100

    def tone(self, freq, ms):
        if freq <= 0:
            time.sleep_ms(ms)
            return
        pwm = PWM(Pin(self.pin), freq=freq)
        pwm.duty_u16(max(0, min(100, self.volume)) * 32768 // 100)  # 100 = 50% duty, the loudest
        time.sleep_ms(ms)
        pwm.duty_u16(0)
        pwm.deinit()

    def play(self, tune, tempo=120, gap_ms=20, on_note=None):
        """Play a tune string. on_note(i, notes), if given, is called just before note i
        sounds, with notes = parse_tune(tune): use it to sync lights or movement.
        Keep it quick, because the time it takes is added to the note."""
        notes = parse_tune(tune)
        beat_ms = 60000 // tempo
        try:
            for i, (name, freq, beats) in enumerate(notes):
                if on_note:
                    on_note(i, notes)
                self.tone(freq, max(int(beat_ms * beats) - gap_ms, 1))
                time.sleep_ms(gap_ms)
        finally:
            Pin(self.pin, Pin.OUT, value=0)  # make sure the buzzer is silent afterwards


def parse_tune(tune):
    """'C5:1 R:0.5' -> [('C5', 523, 1.0), ('R', 0, 0.5)]"""
    notes = []
    for token in tune.split():
        name, _, beats = token.partition(":")
        notes.append((name, note_freq(name), float(beats or 1)))
    return notes


# An original sunny, bouncy tune (written for this robot).
BEACH_DAY = (
    "G4:0.5 C5:0.5 E5:0.5 G5:1 E5:0.5 G5:0.5 A5:1 G5:1 R:0.5 "
    "E5:0.5 F5:0.5 G5:0.5 E5:1 C5:0.5 D5:0.5 E5:2 R:0.5 "
    "G4:0.5 C5:0.5 E5:0.5 G5:1 E5:0.5 G5:0.5 C6:1 A5:1 R:0.5 "
    "G5:0.5 E5:0.5 D5:0.5 C5:0.5 D5:0.5 E5:0.5 C5:2"
)

# An original jazzy tune: low "boom boom", a bluesy slide for the "blah", a "cha cha cha"
# answer, and swung (long-short) licks using the blue notes Eb and Bb.
JAZZ_CAT = (
    "C4:0.5 C4:0.5 Eb5:0.25 E5:0.75 R:0.5 "                         # boom boom blaah
    "G5:0.5 G5:0.5 G5:1 R:0.5 "                                      # cha cha cha
    "C5:0.67 Eb5:0.33 E5:0.67 G5:0.33 A5:0.67 G5:0.33 Bb5:1 R:0.5 "  # swing lick up
    "F4:0.5 F4:0.5 Ab5:0.25 A5:0.75 R:0.5 "                          # boom boom blaah, up a fourth
    "C6:0.5 C6:0.5 C6:1 R:0.5 "                                      # cha cha cha
    "Bb5:0.67 A5:0.33 G5:0.67 F5:0.33 Eb5:0.67 D5:0.33 C5:1 R:0.5 "  # swing lick down
    "G4:0.5 G4:0.5 B4:0.5 D5:0.5 F5:0.67 E5:0.33 Eb5:0.67 D5:0.33 "  # turnaround
    "C5:0.5 C5:0.5 C5:1 R:0.25 G4:0.25 C5:2"                         # cha cha cha... ta-daa
)

# Beethoven's "Ode to Joy" (public domain).
ODE_TO_JOY = (
    "E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 E4:1.5 D4:0.5 D4:2 "
    "E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 D4:1.5 C4:0.5 C4:2"
)

if __name__ == "__main__":
    Buzzer().play(BEACH_DAY, tempo=140)
