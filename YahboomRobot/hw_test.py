# Hardware check that never moves the robot: OLED, LEDs, ultrasonic, and the raw
# line-sensor pins (to work out which GPIOs they are). Press Ctrl-C to stop.
import time
from machine import Pin
from robot import Leds, Oled, Ultrasonic

oled = Oled()
leds = Leds()
sonar = Ultrasonic()
line = [Pin(p, Pin.IN) for p in (2, 3, 4, 5)]  # suspected line sensors

for colour in ((40, 0, 0), (0, 40, 0), (0, 0, 40)):
    leds.fill(*colour)
    time.sleep_ms(300)
leds.off()

try:
    while True:
        d = sonar.median_cm(3)
        dist = "none" if d is None else "%.1f cm" % d
        bits = "".join(str(p.value()) for p in line)
        oled.lines("Yahboom Pico car", "", "dist " + dist, "GP2-5 " + bits)
        print("distance", dist, "GP2-5", bits)
        time.sleep_ms(200)
finally:
    leds.off()
    oled.lines("stopped")
