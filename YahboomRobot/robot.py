# Driver for the Yahboom Pico robot car (expansion board YB-EPT03-V1.0) on a Pico 2.
#
# Pin map. Verified pins come from Yahboom's pico_car.py that shipped on the board,
# except the OLED, which was found with an I2C scan:
#   Motors     GP10/GP11 (right A/B), GP12/GP13 (left A/B), PWM, 1 kHz
#   Servos     S1..S4 = GP18..GP21, 50 Hz here (Yahboom used 100 Hz)
#   RGB LEDs   WS2812 data on GP6
#   Ultrasonic trig GP0, echo GP1
#   IR receiver GP7
#   OLED       SSD1306 128x64, I2C1 SCL GP15 / SDA GP14, address 0x3C
#   Buzzer     GP22 (see buzzer.py)
#   Battery    voltage divider on ADC GP28 (1.39 V read with the battery on; ratio unknown)
# Not verified yet: line sensors, probably GP2..GP5 (they change state when the battery is on).

import time
import framebuf
import neopixel
from machine import Pin, PWM, I2C, time_pulse_us

_MAX_DUTY = 65535


class Motors:
    """Tank-style drive. Speeds run from -100 (full reverse) to 100 (full forward)."""

    def __init__(self, freq=1000):
        self._r_a = PWM(Pin(10), freq=freq)
        self._r_b = PWM(Pin(11), freq=freq)
        self._l_a = PWM(Pin(12), freq=freq)
        self._l_b = PWM(Pin(13), freq=freq)
        self.stop()

    @staticmethod
    def _duty(speed):
        speed = max(-100, min(100, speed))
        return abs(speed) * _MAX_DUTY // 100, speed

    def drive(self, left, right):
        # Yahboom's Car_Run drives R_A and L_B for forward, so the two sides are mirrored.
        d, s = self._duty(right)
        self._r_a.duty_u16(d if s > 0 else 0)
        self._r_b.duty_u16(d if s < 0 else 0)
        d, s = self._duty(left)
        self._l_b.duty_u16(d if s > 0 else 0)
        self._l_a.duty_u16(d if s < 0 else 0)

    def forward(self, speed=50):
        self.drive(speed, speed)

    def backward(self, speed=50):
        self.drive(-speed, -speed)

    def spin_left(self, speed=50):
        self.drive(-speed, speed)

    def spin_right(self, speed=50):
        self.drive(speed, -speed)

    def stop(self):
        for p in (self._r_a, self._r_b, self._l_a, self._l_b):
            p.duty_u16(0)


class Servo:
    """Hobby servo on header S1..S4. angle() assumes a 180-degree servo, 0.5-2.5 ms pulse."""

    def __init__(self, num):
        if num not in (1, 2, 3, 4):
            raise ValueError("servo number must be 1-4")
        self._pwm = PWM(Pin(17 + num), freq=50)

    def angle(self, degrees, span=180):
        degrees = max(0, min(span, degrees))
        pulse_us = 500 + 2000 * degrees / span
        self._pwm.duty_u16(int(pulse_us * _MAX_DUTY / 20000))

    def off(self):
        self._pwm.duty_u16(0)


class Ultrasonic:
    def __init__(self, trig=0, echo=1):
        self._trig = Pin(trig, Pin.OUT, value=0)
        self._echo = Pin(echo, Pin.IN)

    def distance_cm(self):
        """Distance in cm, or None if there was no echo (nothing within about 4 m)."""
        self._trig.value(0)
        time.sleep_us(2)
        self._trig.value(1)
        time.sleep_us(10)
        self._trig.value(0)
        us = time_pulse_us(self._echo, 1, 30000)
        if us < 0:
            return None
        return us / 58.0

    def median_cm(self, samples=5):
        readings = []
        for _ in range(samples):
            d = self.distance_cm()
            if d is not None and d < 400:  # 400+ cm means no real echo
                readings.append(d)
            time.sleep_ms(60)  # the sensor misses the next echo if pinged sooner
        if not readings:
            return None
        readings.sort()
        return readings[len(readings) // 2]


class Leds:
    """WS2812 LEDs on GP6. The count is a guess: extra pixels are harmless."""

    def __init__(self, count=8, pin=6):
        self.np = neopixel.NeoPixel(Pin(pin), count)
        self.count = count

    def fill(self, r, g, b):
        self.np.fill((r, g, b))
        self.np.write()

    def set(self, i, r, g, b):
        self.np[i] = (r, g, b)
        self.np.write()

    def off(self):
        self.fill(0, 0, 0)


class Oled(framebuf.FrameBuffer):
    """Minimal SSD1306 128x64 I2C driver. Use the FrameBuffer methods (text, rect, ...) then show()."""

    def __init__(self, width=128, height=64, addr=0x3C):
        self.width, self.height, self.addr = width, height, addr
        self.i2c = I2C(1, scl=Pin(15), sda=Pin(14), freq=400000)
        self.buf = bytearray(width * height // 8)
        super().__init__(self.buf, width, height, framebuf.MONO_VLSB)
        for cmd in (0xAE, 0x20, 0x00, 0x40, 0xA1, 0xA8, height - 1, 0xC8, 0xD3, 0x00,
                    0xDA, 0x12, 0xD5, 0x80, 0xD9, 0xF1, 0xDB, 0x30, 0x81, 0xFF,
                    0xA4, 0xA6, 0x8D, 0x14, 0xAF):
            self._cmd(cmd)
        self.fill(0)
        self.show()

    def _cmd(self, c):
        self.i2c.writeto(self.addr, bytes((0x80, c)))

    def show(self):
        for c in (0x21, 0, self.width - 1, 0x22, 0, self.height // 8 - 1):
            self._cmd(c)
        self.i2c.writevto(self.addr, (b"\x40", self.buf))

    def lines(self, *text):
        """Clear the screen and print up to 8 lines of text."""
        self.fill(0)
        for i, t in enumerate(text[:8]):
            self.text(str(t), 0, i * 8)
        self.show()

    def big_text(self, text, x, y, scale=2, col=1):
        """Draw text with the built-in 8x8 font blown up scale times (no show())."""
        glyph = framebuf.FrameBuffer(bytearray(8), 8, 8, framebuf.MONO_VLSB)
        for n, ch in enumerate(text):
            glyph.fill(0)
            glyph.text(ch, 0, 0, 1)
            for gy in range(8):
                for gx in range(8):
                    if glyph.pixel(gx, gy):
                        self.fill_rect(x + (n * 8 + gx) * scale, y + gy * scale, scale, scale, col)

    def shout(self, *lines, scale=3):
        """Clear the screen and show big centred lines. Each character is 8*scale pixels
        wide, so scale 2 fits 8 characters per line, 3 fits 5, 4 fits 4."""
        self.fill(0)
        h = 8 * scale
        y = (self.height - h * len(lines)) // 2
        for line in lines:
            self.big_text(line, (self.width - len(line) * h) // 2, y, scale)
            y += h
        self.show()


class Robot:
    def __init__(self):
        self.motors = Motors()
        self.sonar = Ultrasonic()
        self.leds = Leds()
        self.oled = Oled()

    def wait_for_wave(self, *message):
        """Safe start: wait until a hand comes within 10 cm of the sensor and is taken away."""
        self.oled.lines(*(message or ("Wave hand in", "front of sensor", "to start")))
        self.leds.fill(30, 20, 0)
        while True:
            d = self.sonar.median_cm(3)
            if d is not None and d < 10:
                break
        self.leds.fill(0, 0, 40)
        while True:
            d = self.sonar.median_cm(3)
            if d is None or d > 25:
                break
        self.leds.off()

    def shutdown(self):
        self.motors.stop()
        self.leds.off()
