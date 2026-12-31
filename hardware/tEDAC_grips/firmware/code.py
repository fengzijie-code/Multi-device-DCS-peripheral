"""
TEDAC LHG + RHG grips -> USB HID joystick  (CircuitPython, Raspberry Pi Pico / RP2040)

Hardware
  * Raspberry Pi Pico (RP2040) running CircuitPython 9/10  (inside LHG)
  * 4 x MCP23017 I2C GPIO expanders  0x20 = LHG-A, 0x21 = LHG-B,
                                     0x22 = RHG-A, 0x23 = RHG-B
  * 1 x ADS1115 I2C ADC (0x48)  AIN0 = MAN TRK X, AIN1 = MAN TRK Y
  * I2C: SDA = GP4, SCL = GP5, 100 kHz, external 4.7k pull-ups to 3V3
  * all switch contacts: common to GND, signal to MCP pin (internal pull-ups on)

USB report (no report ID):
  byte 0..7  : 64 buttons, little-endian bitfield (bit 0 = button 1)
  byte 8..9  : X axis 0..4095 (MAN TRK X), little-endian
  byte 10..11: Y axis 0..4095 (MAN TRK Y), little-endian

No external libraries needed - MCP23017 / ADS1115 are driven directly.
Copy this file to the CIRCUITPY drive as code.py, then bind the buttons and the
X/Y axes in DCS (AH-64D CPG profile).

Button map (also in ../wiring_map.csv):
  1 IAT            2 OFS            3 FOV_W        4 FOV_M        5 FOV_N
  6 FOV_Z          7 VIDEO_REC      8 SENSOR_FLIR  9 SENSOR_TV    10 SENSOR_DVO
  11 WAS_GUN       12 WAS_RKT       13 WAS_MSL     14 WAS_ATA     15 STORE
  16 UPDT          17 FCR_GTM       18 FCR_RMAP     19 FCR_ATM     20 FCR_TPM
  21 CUR_UP        22 CUR_DOWN      23 CUR_LEFT    24 CUR_RIGHT   25 CUR_ENTER
  26 CUR_DISP_SEL  27 WPN_TRIG1     28 WPN_TRIG2    29 FCR_SCAN_S  30 FCR_SCAN_C
  31 CUED          32 LMC           33 CAGE        34 SCAN_W      35 SCAN_M
  36 SCAN_N        37 SCAN_Z        38 C_SCOPE     39 FLIR_POL    40 LT_A
  41 LT_O          42 LT_M          43 SIGHT_HMD   44 SIGHT_FCR   45 SIGHT_TADS
  46 SIGHT_LINK    47 IAT_POL_W     48 IAT_POL_A   49 IAT_POL_B   50 SIGHT_SLAVE
  51 MAN_TRK_PUSH  52 DISPLAY_ZOOM  53 LRFD_TRIG1  54 LRFD_TRIG2  55 MTT_PLUS
  56 MTT_MINUS     57 CUR_ENTER_RHG 58 HDD_HOD     59 MISSILE_ADV
  (60..64 unused)
"""
import time

import board
import busio
import usb_hid

# ---------------------------------------------------------------------------
# HID: 64 buttons + 2 x 16-bit axes (X, Y)
# ---------------------------------------------------------------------------
REPORT_DESCRIPTOR = bytes((
    0x05, 0x01,        # Usage Page (Generic Desktop)
    0x09, 0x04,        # Usage (Joystick)
    0xA1, 0x01,        # Collection (Application)
    0x05, 0x09,        #   Usage Page (Button)
    0x19, 0x01,        #   Usage Minimum (Button 1)
    0x29, 0x40,        #   Usage Maximum (Button 64)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x01,        #   Logical Maximum (1)
    0x75, 0x01,        #   Report Size (1)
    0x95, 0x40,        #   Report Count (64)
    0x81, 0x02,        #   Input (Data, Var, Abs)
    0x05, 0x01,        #   Usage Page (Generic Desktop)
    0x09, 0x30,        #   Usage (X)
    0x09, 0x31,        #   Usage (Y)
    0x15, 0x00,        #   Logical Minimum (0)
    0x26, 0xFF, 0x0F,  #   Logical Maximum (4095)
    0x75, 0x10,        #   Report Size (16)
    0x95, 0x02,        #   Report Count (2)
    0x81, 0x02,        #   Input (Data, Var, Abs)
    0xC0,              # End Collection
))

TEDAC_HID = usb_hid.Device(
    report_descriptor=REPORT_DESCRIPTOR,
    usage_page=0x01,
    usage=0x04,
    report_ids=(0,),
    in_report_lengths=(12,),
    out_report_lengths=(0,),
)

usb_hid.enable((TEDAC_HID,))
time.sleep(1.0)
while not usb_hid.devices:
    time.sleep(0.1)
hid = usb_hid.devices[0]

# ---------------------------------------------------------------------------
# I2C helpers
# ---------------------------------------------------------------------------
i2c = busio.I2C(board.GP5, board.GP4, frequency=100_000)


class MCP23017:
    """Minimal MCP23017 driver: 16 inputs, pull-ups on, BANK=0."""

    def __init__(self, addr):
        self.addr = addr
        self._w(0x0A, 0x00)          # IOCON: BANK=0, sequential mode
        self._w(0x00, 0xFF)          # IODIRA: inputs
        self._w(0x01, 0xFF)          # IODIRB: inputs
        self._w(0x0C, 0xFF)          # GPPUA: pull-ups
        self._w(0x0D, 0xFF)          # GPPUB: pull-ups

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
        # MUX: AIN0-GND = 001, AIN1-GND = 010  (datasheet: 000 would be AIN0-AIN1 differential)
        cfg = 0x8383 | (0x1000 if ch == 0 else 0x2000)   # OS=1, PGA=4096, SS, 128SPS
        while not i2c.try_lock():
            pass
        try:
            i2c.writeto(self.addr, bytes((0x01, cfg >> 8, cfg & 0xFF)))
        finally:
            i2c.unlock()
        time.sleep(0.012)
        while not i2c.try_lock():
            pass
        try:
            buf = bytearray(2)
            i2c.readfrom_mem_into(self.addr, 0x00, buf)
            raw = (buf[0] << 8) | buf[1]
            return raw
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
        return 13200


# auto-zero centre (average a few samples at boot)
if AUTO_ZERO_ON_BOOT:
    sx = sy = 0
    for _ in range(16):
        sx += read_axis_raw(0)
        sy += read_axis_raw(1)
        time.sleep(0.012)
    AX_CX, AX_CY = sx // 16, sy // 16
else:
    AX_CX, AX_CY = 13200, 13200

# ---------------------------------------------------------------------------
# main loop
# ---------------------------------------------------------------------------
stable = [0, 0, 0, 0]       # last stable raw words (active low)
cand = [0, 0, 0, 0]
cnt = [0, 0, 0, 0]
DEBOUNCE_N = 3

while True:
    try:
        for i in range(4):
            raw = mcp[i].read()
            if raw != cand[i]:
                cand[i] = raw
                cnt[i] = 0
            elif raw != stable[i]:
                cnt[i] += 1
                if cnt[i] >= DEBOUNCE_N:
                    stable[i] = raw
    except Exception:
        # I2C hiccup: keep last state, try again next frame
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
    rx = read_axis_raw(0)
    ry = read_axis_raw(1)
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

    try:
        hid.send_report(report)
    except Exception:
        pass

    time.sleep(0.008)      # ~100 Hz polling
