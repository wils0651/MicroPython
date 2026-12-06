# Obstacle avoidance: drive forward, and back up and turn when something is close.
# Safe start: nothing moves until you hold a hand within 10 cm of the ultrasonic sensor
# and then take it away. Stops after RUN_SECONDS, or on Ctrl-C.
import time
import random
from robot import Robot

SPEED = 45          # 0-100
TOO_CLOSE_CM = 20
RUN_SECONDS = 60

bot = Robot()


def wait_for_wave():
    bot.wait_for_wave()
    for n in (3, 2, 1):
        bot.oled.lines("Starting in", str(n))
        time.sleep(1)


def run():
    end = time.ticks_add(time.ticks_ms(), RUN_SECONDS * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        d = bot.sonar.median_cm(3)
        if d is not None and d < TOO_CLOSE_CM:
            bot.leds.fill(40, 0, 0)
            bot.oled.lines("Obstacle!", "%.0f cm" % d)
            bot.motors.backward(SPEED)
            time.sleep_ms(400)
            turn = bot.motors.spin_left if random.getrandbits(1) else bot.motors.spin_right
            turn(SPEED)
            time.sleep_ms(350 + random.getrandbits(8))
        else:
            bot.leds.fill(0, 40, 0)
            bot.oled.lines("Driving", "none" if d is None else "%.0f cm" % d)
            bot.motors.forward(SPEED)
        time.sleep_ms(50)


try:
    wait_for_wave()
    run()
finally:
    bot.shutdown()
    bot.oled.lines("Done")
