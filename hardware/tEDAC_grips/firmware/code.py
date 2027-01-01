"""
TEDAC LHG + RHG grips -> USB HID joystick  (CircuitPython, Raspberry Pi Pico / RP2040)

Hardware
  * Raspberry Pi Pico (RP2040) running CircuitPython 9/10  (inside LHG)
  * 4 x MCP23017 I2C GPIO expanders  0x20 = LHG-A, 0x21 = LHG-B,
                                     0x22 = RHG-A, 0x23 = RHG-B
  * 1 x ADS1115 I2C ADC (0x48)  AIN0 = MAN TRK X, AIN1 = MAN TRK Y  (AIN3 grounded or floating ok,
    MUX uses AINx vs GND single-ended)
  * I2C: SDA = GP4, SCL = GP5, 100 kHz, external 4.7k pull-ups to 3V3
  * all switch contacts: common to GND, signal to MCP pin (internal pull-ups on)

**boot.py must be on CIRCUITPY too** (it declares the custom HID device before USB
enumerates; usb_hid.enable() cannot be called from code.py).

USB report (no report ID):
  byte 0..7  : 64 buttons, little-endian bitfield (bit 0 = button 1)
  byte 8..9  : X axis 0..4095 (MAN TRK X), little-endian
  byte 10..11: Y axis 0..4095 (MAN TRK Y), little-endian

Loop rate is about 30-35 Hz (two ADS1115 single-shot conversions of ~10 ms dominate).
"""
import time

import board
import busio
import usb_hid

# the custom HID device (64 buttons + X/Y axes) is enabled in boot.py
try:
    time.sleep(0.3)
    hid = usb_hid.devices[0]
except Exception:
    hid = None

# ---------------------------------------------------------------------------
# I2C helpers
# ---------------------------------------------------------------------------
i2c = busio.I2C(board.GP5, board.GP4, frequency=100_000)


class MCP23017:
    """Minimal MCP23017 driver: 16 inputs, pull-ups on, BANK=0."""

    def __init__(self, addr):
        self.addr = addr
        self.ok = True
        try:
            self._w(0x0A, 0x00)          # IOCON: BANK=0, sequential mode
            self._w(0x00, 0xFF)          # IODIRA: inputs
            self._w(0x01, 0xFF)          # IODIRB: inputs
            self._w(0x0C, 0xFF)          # GPPUA: pull-ups
            self._w(0x0D, 0xFF)          # GPPUB: pull-ups
        except Exception:
            self.ok = False

    def _w(self, reg, val):
        while not i2c.try_lock():
            pass
        try:
            i2c.writeto(self.addr, bytes((reg, val)))
        finally:
            i2c.unlock()

    def read(self):
        while not i2c.try_lock():
            pass
        try:
            buf = bytearray(2)
            # 0x12 = GPIOA, 0x13 = GPIOB (auto-increment in sequential mode)
            i2c.readfrom_mem_into(self.addr, 0x12, buf)
            return buf[0] | (buf[1] << 8)
        finally:
            i2c.unlock()


class ADS1115:
    """Minimal ADS1115 single-shot reader (AINx vs GND, +/-4.096 V, 128 SPS)."""

    def __init__(self, addr=0x48):
        self.addr = addr

    def read(self, ch):
        # MUX[2:0] = 100 -> AIN0 vs GND (0x4000), 101 -> AIN1 vs GND (0x5000)
        # (001/010 would be AIN0/AIN1 vs AIN3 - wrong for a single-ended pot!)
        mux = 0x4000 if ch == 0 else 0x5000
        cfg = 0x8383 | mux        # OS=1, PGA=4096, single-shot, 128 SPS, comparator off
        while not i2c.try_lock():
            pass
        try:
            i2c.writeto(self.addr, bytes((0x01, cfg >> 8, cfg & 0xFF)))
        finally:
            i2c.unlock()
        time.sleep(0.010)
        while not i2c.try_lock():
            pass
        try:
            buf = bytearray(2)
            i2c.readfrom_mem_into(self.addr, 0x00, buf)
            return (buf[0] << 8) | buf[1]
        finally:
            i2c.unlock()


# ---------------------------------------------------------------------------
# mapping tables
# ---------------------------------------------------------------------------
mcp = [MCP23017(0x20), MCP23017(0x21), MCP23017(0x22), MCP23017(0x23)]
ads = ADS1115(0x48)

# (chip index, physical bit, HID button number 1..64)
# LHG = chip 0/1, RHG = chip 2/3
BUTTON_MAP = [
    # LHG-A (0x20)
    (0, 0, 1), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 6), (0, 6, 7),
    # bit 7 = sensor slide A -> handled as virtual buttons 8/9/10
    (0, 8, 11), (0, 9, 12), (0, 10, 13), (0, 11, 14), (0, 12, 15), (0, 13, 16),
    (0, 14, 17), (0, 15, 18),
    # LHG-B (0x21)
    (1, 0, 19), (1, 1, 20), (1, 2, 21), (1, 3, 22), (1, 4, 23), (1, 5, 24),
    (1, 6, 25), (1, 7, 26), (1, 8, 27), (1, 9, 28), (1, 10, 29), (1, 11, 30),
    (1, 12, 31), (1, 13, 32), (1, 14, 33),
    # bit 15 = sensor slide B -> virtual buttons 8/9/10
    # RHG-A (0x22)
    (2, 0, 34), (2, 1, 35), (2, 2, 36), (2, 3, 37), (2, 4, 38), (2, 5, 39),
    (2, 6, 40), (2, 7, 42),                       # LT slide A/M
    (2, 8, 43), (2, 9, 44), (2, 10, 45), (2, 11, 46),
    (2, 12, 47), (2, 13, 49),                     # IAT polarity slide W/B
    (2, 14, 50), (2, 15, 51),
    # RHG-B (0x23)
    (3, 0, 52), (3, 1, 53), (3, 2, 54), (3, 3, 55), (3, 4, 56),
    (3, 5, 57), (3, 6, 58), (3, 7, 59),
]

# MAN TRK thumbstick calibration (raw ADS1115 counts, AINx vs GND, 3.3 V supply)
AUTO_ZERO_ON_BOOT = True       # keep thumbstick centred while powering up
AXIS_SPAN = 8500               # raw counts from centre to full deflection (tune)
INVERT_X = False
INVERT_Y = False


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def read_axis_raw(ch):
    try:
        raw = ads.read(ch)
        return raw if raw >= 0 else 0
    except Exception:
        return None


# auto-zero centre (average a few samples at boot); if ADS is missing keep defaults
AX_CX, AX_CY = 13200, 13200
if AUTO_ZERO_ON_BOOT:
    sx = sy = n = 0
    for _ in range(12):
        vx, vy = read_axis_raw(0), read_axis_raw(1)
        if vx is not None and vy is not None:
            sx += vx; sy += vy; n += 1
        time.sleep(0.02)
    if n:
        AX_CX, AX_CY = sx // n, sy // n

# ---------------------------------------------------------------------------
# main loop
# ---------------------------------------------------------------------------
stable = [0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF]   # all released (active low); never report all-pressed at boot
cand = [0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF]
cnt = [0, 0, 0, 0]
DEBOUNCE_N = 3
AX_LAST = [AX_CX, AX_CY]


def read_transient(ch):
    global AX_LAST
    try:
        raw = ads.read(ch)
        AX_LAST[ch] = raw if raw >= 0 else 0
    except Exception:
        pass
    return AX_LAST[ch]


while True:
    # read each MCP independently: one bad chip must not stop the rest of the frame
    try:
        for i in range(4):
            try:
                raw = mcp[i].read()
            except Exception:
                continue
            if raw != cand[i]:
                cand[i] = raw
                cnt[i] = 0
            elif raw != stable[i]:
                cnt[i] += 1
                if cnt[i] >= DEBOUNCE_N:
                    stable[i] = raw
    except Exception:
        time.sleep(0.02)
        continue

    pressed = [~s & 0xFFFF for s in stable]     # active low -> active high

    buttons = 0
    for chip, bit, btn in BUTTON_MAP:
        if pressed[chip] & (1 << bit):
            buttons |= 1 << (btn - 1)

    # virtual 3-position switches (two contacts, centre = neither)
    sens_a = bool(pressed[0] & (1 << 7))
    sens_b = bool(pressed[1] & (1 << 15))
    if sens_a:
        buttons |= 1 << (8 - 1)                 # FLIR
    elif sens_b:
        buttons |= 1 << (10 - 1)                # DVO
    else:
        buttons |= 1 << (9 - 1)                 # TV
    lt_a = bool(pressed[2] & (1 << 6))
    lt_b = bool(pressed[2] & (1 << 7))
    if not lt_a and not lt_b:
        buttons |= 1 << (41 - 1)                # LT = O (off)
    iat_w = bool(pressed[2] & (1 << 12))
    iat_b = bool(pressed[2] & (1 << 13))
    if not iat_w and not iat_b:
        buttons |= 1 << (48 - 1)                # IAT polarity = A (auto)

    # thumbstick axes
    rx = read_transient(0)
    ry = read_transient(1)
    ax = 2048 + ((rx - AX_CX) * 2048 // AXIS_SPAN)
    ay = 2048 + ((ry - AX_CY) * 2048 // AXIS_SPAN)
    if INVERT_X:
        ax = 4095 - ax
    if INVERT_Y:
        ay = 4095 - ay
    ax = clamp(ax, 0, 4095)
    ay = clamp(ay, 0, 4095)

    report = bytearray(12)
    for i in range(8):
        report[i] = (buttons >> (8 * i)) & 0xFF
    report[8] = ax & 0xFF
    report[9] = (ax >> 8) & 0xFF
    report[10] = ay & 0xFF
    report[11] = (ay >> 8) & 0xFF

    if hid is None:
        try:
            hid = usb_hid.devices[0]
        except Exception:
            hid = None
    if hid is not None:
        try:
            hid.send_report(report)
        except Exception:
            pass

    time.sleep(0.006)
