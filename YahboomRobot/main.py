# Runs at every start-up: drive the car with the IR remote, or start the dance party.
#   arrows  drive while held; the car stops about 1/6 s after you let go
#   OK      stop
#   9       dance party, wheels moving
#   0       dance party, wheels still (safe on a desk)
# KEY1 on the YB-EPT03 board is wired to the Pico's reset line: it restarts this program.
# (USB detection on GP24 can't be used here: the board powers the Pico through VBUS,
# so GP24 reads 1 on battery too.)
# Connecting with mpremote or Thonny stops it.
import time
import dance
from ir_remote import IrRemote

# Remote button codes (NEC address 0xFF00), read from this remote.
UP, DOWN, LEFT, RIGHT, OK, ZERO, NINE = 1, 9, 4, 6, 5, 13, 26

DRIVE_SPEED = 60    # 0-100
TURN_SPEED = 30
HOLD_MS = 160       # stop if no signal for this long (a held button repeats every ~110 ms)

#           label    (left, right) wheel speeds            LED colour
DRIVE = {
    UP:    ("FWD",   (DRIVE_SPEED, DRIVE_SPEED),       (0, 40, 0)),
    DOWN:  ("BACK",  (-DRIVE_SPEED, -DRIVE_SPEED),     (40, 0, 0)),
    LEFT:  ("LEFT",  (-TURN_SPEED, TURN_SPEED),        (40, 25, 0)),
    RIGHT: ("RIGHT", (TURN_SPEED, -TURN_SPEED),        (40, 25, 0)),
}

bot = dance.bot
remote = IrRemote()


def ready_screen():
    # Double-size text: 4 lines of up to 8 characters fill the 128x64 screen.
    o = bot.oled
    o.fill(0)
    for row, line in enumerate(("^v<> GO", "OK STOP", "9 DANCE", "0 STILL")):
        o.big_text(line, 0, row * 16, 2)
    o.show()


def stop():
    bot.motors.stop()
    bot.leds.off()


ready_screen()
driving = None      # the arrow button currently held, if any
last_signal = 0

while True:
    key = remote.read()
    now = time.ticks_ms()

    if key == IrRemote.REPEAT:
        if driving is not None:
            last_signal = now             # button still held: keep going
    elif key in DRIVE:
        label, (left, right), colour = DRIVE[key]
        bot.motors.drive(left, right)
        if key != driving:
            bot.leds.fill(*colour)
            bot.oled.shout(label, scale=3)
        driving, last_signal = key, now
    elif key == OK:
        stop()
        driving = None
        ready_screen()
    elif key in (NINE, ZERO):
        stop()
        driving = None
        dance.party(move=(key == NINE), wave=False)
        ready_screen()

    if driving is not None and time.ticks_diff(now, last_signal) > HOLD_MS:
        stop()                            # button released (or signal lost)
        driving = None
        ready_screen()

    time.sleep_ms(10)
