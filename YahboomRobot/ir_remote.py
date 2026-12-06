# NEC infrared remote decoder for the receiver on GP7, using pin interrupts.
# The receiver's output idles high and goes low during each IR burst, so only falling
# edges matter: the gaps between them are ~13.5 ms (start), ~1.1 ms (0 bit),
# ~2.25 ms (1 bit), or ~11.25 ms (start of a "button still held" repeat code).
#
#   r = IrRemote()
#   while True:
#       key = r.read()      # None, IrRemote.REPEAT, or the button's command number
import array
import time
from machine import Pin

_MAX_EDGES = 80


class IrRemote:
    REPEAT = -1

    def __init__(self, pin=7):
        self._edges = array.array("L", bytes(4 * _MAX_EDGES))
        self._n = 0
        self.address = None
        self.raw = []           # gaps (us) of the last message, for debugging
        self._pin = Pin(pin, Pin.IN, Pin.PULL_UP)
        self._pin.irq(self._on_edge, Pin.IRQ_FALLING)

    def _on_edge(self, _pin):
        if self._n < _MAX_EDGES:
            self._edges[self._n] = time.ticks_us()
            self._n += 1

    def read(self):
        """Return the command of a finished message (or REPEAT), else None. Call often."""
        n = self._n
        if n == 0 or time.ticks_diff(time.ticks_us(), self._edges[n - 1]) < 20000:
            return None  # nothing yet, or a message is still arriving
        gaps = [time.ticks_diff(self._edges[i + 1], self._edges[i]) for i in range(n - 1)]
        self._n = 0
        self.raw = gaps
        return self._decode(gaps)

    def _decode(self, gaps):
        for start, g in enumerate(gaps):
            if 12000 < g < 15000 and len(gaps) - start > 32:
                value = 0
                for bit, d in enumerate(gaps[start + 1:start + 33]):
                    if 1800 < d < 2700:
                        value |= 1 << bit
                    elif not 800 < d < 1500:
                        return None
                addr, cmd, inv = value & 0xFFFF, (value >> 16) & 0xFF, value >> 24
                if cmd ^ inv != 0xFF:
                    return None
                self.address = addr
                return cmd
            if 10000 < g < 12000:
                return self.REPEAT
        return None

    def wait(self, timeout_ms=None):
        """Block until a button is pressed (not a repeat). Returns its command, or None on timeout."""
        start = time.ticks_ms()
        while timeout_ms is None or time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
            key = self.read()
            if key is not None and key != self.REPEAT:
                return key
            time.sleep_ms(10)
        return None
