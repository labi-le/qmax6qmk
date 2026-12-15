#!/usr/bin/env python3
import json
import os
import select
import sys

HIDRAW_CLASS = "/sys/class/hidraw"
HID_ID = "HID_ID=0003:00003434:00000860"
DESCRIPTOR_PREFIX = bytes([0x06, 0x60, 0xFF])
REPORT_SIZE = 32
READ_TIMEOUT = 0.5
BACKUP = "/home/labile/keychron-q6-max-backup/Keymap-Q6 Max Knob-15-17-36.json"


def find_node():
    for name in sorted(os.listdir(HIDRAW_CLASS)):
        device = os.path.join(HIDRAW_CLASS, name, "device")
        try:
            with open(os.path.join(device, "uevent")) as handle:
                lines = handle.read().splitlines()
        except OSError:
            continue
        if HID_ID not in [line.strip() for line in lines]:
            continue
        try:
            with open(os.path.join(device, "report_descriptor"), "rb") as handle:
                prefix = handle.read(len(DESCRIPTOR_PREFIX))
        except OSError:
            continue
        if prefix != DESCRIPTOR_PREFIX:
            continue
        return os.path.join("/dev", name)
    return None


def request(node, payload, timeout=READ_TIMEOUT):
    frame = bytes([0]) + bytes(payload)
    frame += bytes(REPORT_SIZE + 1 - len(frame))
    fd = os.open(node, os.O_RDWR)
    try:
        os.write(fd, frame)
        readable, _, _ = select.select([fd], [], [], timeout)
        if not readable:
            return None
        return os.read(fd, REPORT_SIZE)
    finally:
        os.close(fd)


def get_keycode(node, layer, row, col):
    response = request(node, [0x04, layer, row, col])
    if not response or len(response) < 6 or response[0] == 0xFF:
        return None
    return (response[4] << 8) | response[5]


def set_keycode(node, layer, row, col, keycode):
    request(node, [0x05, layer, row, col, (keycode >> 8) & 0xFF, keycode & 0xFF])


def get_encoder(node, layer, encoder, clockwise):
    response = request(node, [0x14, layer, encoder, 1 if clockwise else 0])
    if not response or len(response) < 6 or response[0] == 0xFF:
        return None
    return (response[4] << 8) | response[5]


def set_encoder(node, layer, encoder, clockwise, keycode):
    request(node, [0x15, layer, encoder, 1 if clockwise else 0, (keycode >> 8) & 0xFF, keycode & 0xFF])


def get_macro_size(node):
    response = request(node, [0x0D])
    if not response or len(response) < 3 or response[0] == 0xFF:
        return None
    return (response[1] << 8) | response[2]


def get_macro_buffer(node, offset, size):
    response = request(node, [0x0E, (offset >> 8) & 0xFF, offset & 0xFF, size])
    if not response or len(response) < 4 + size or response[0] == 0xFF:
        return None
    return bytes(response[4:4 + size])


def set_macro_buffer(node, offset, data):
    payload = [0x0F, (offset >> 8) & 0xFF, offset & 0xFF, len(data)] + list(data)
    request(node, payload)


def restore_macro(node):
    size = get_macro_size(node)
    if not size:
        print("macro buffer unavailable")
        return
    if size > 1:
        set_macro_buffer(node, size - 1, b"\xff")
    macro = b"commit, push" + bytes([1, 1, 0x28]) + b"\x00"
    for offset in range(0, len(macro), 28):
        set_macro_buffer(node, offset, macro[offset:offset + 28])
    if size > 1:
        set_macro_buffer(node, size - 1, b"\x00")
    print("macro restored", len(macro), "bytes")
    print("macro readback", get_macro_buffer(node, 0, len(macro)))


def main():
    node = find_node()
    if not node:
        print("keyboard raw HID not found")
        return 1
    print("node", node)
    with open(BACKUP, encoding="utf-8") as handle:
        backup = json.load(handle)
    print("before layer2 row0 col17", get_keycode(node, 2, 0, 17))
    written = 0
    for layer, entries in enumerate(backup["keymap"]):
        for entry in entries:
            set_keycode(node, layer, entry["row"], entry["col"], entry["val"])
            written += 1
    print("keycodes written", written)
    mismatches = []
    for layer, entries in enumerate(backup["keymap"]):
        for entry in entries:
            actual = get_keycode(node, layer, entry["row"], entry["col"])
            if actual != entry["val"]:
                mismatches.append((layer, entry["row"], entry["col"], entry["val"], actual))
    print("keycode mismatches", len(mismatches))
    for mismatch in mismatches[:10]:
        print("mismatch", mismatch)
    encoders = 0
    for entry in backup.get("knobs", []):
        if get_encoder(node, entry["layer"], entry["ei"], True) is not None:
            set_encoder(node, entry["layer"], entry["ei"], False, entry["left"])
            set_encoder(node, entry["layer"], entry["ei"], True, entry["right"])
            encoders += 1
    print("encoders restored", encoders)
    restore_macro(node)
    print("after layer2 row0 col17", get_keycode(node, 2, 0, 17))
    return 0


if __name__ == "__main__":
    sys.exit(main())
