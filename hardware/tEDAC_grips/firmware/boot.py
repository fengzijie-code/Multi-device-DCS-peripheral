"""
boot.py - runs BEFORE USB enumerates (CircuitPython). Custom HID devices can only
be enabled here; calling usb_hid.enable() later (in code.py) raises
RuntimeError("Cannot change USB devices now").

TEDAC grips HID: 64 buttons + 2 x 16-bit absolute axes (X, Y), no report ID.
Copy BOTH boot.py and code.py to the CIRCUITPY drive root.
"""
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
