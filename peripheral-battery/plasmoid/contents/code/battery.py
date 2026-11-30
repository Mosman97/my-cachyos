# SPDX-License-Identifier: MIT
"""Publish the mouse and keyboard battery levels on D-Bus."""

import asyncio
import fcntl
import os
from pathlib import Path
import sys

from dbus_next.aio import MessageBus
from dbus_next.constants import NameFlag, PropertyAccess, RequestNameReply
from dbus_next.service import ServiceInterface, dbus_property


BUS_NAME = "io.github.attackshark.X3Battery"
OBJECT_PATH = "/io/github/attackshark/X3Battery"
MOUSE_HID_ID = "0003:00001D57:0000FA60"
KEYBOARD_HID_ID = "0003:00003151:00005038"
UNKNOWN = -1
# The receiver normally sends a battery report every few seconds.
BATTERY_TIMEOUT = 18
RECONNECT_DELAY = 3
KEYBOARD_POLL_INTERVAL = 30
KEYBOARD_REPORT_SIZE = 65  # Report ID plus 64 bytes of data.
# HIDIOCSFEATURE(65) and HIDIOCGFEATURE(65) from linux/hidraw.h on CachyOS.
SET_FEATURE = 0xC0414806
GET_FEATURE = 0xC0414807


def report_ids(descriptor):
    """Return the input and feature report IDs from a HID descriptor."""
    inputs, features = set(), set()
    report_id = 0
    stack = []
    offset = 0
    while offset < len(descriptor):
        prefix = descriptor[offset]
        if prefix == 0xFE:  # Long item
            if offset + 2 >= len(descriptor):
                break
            offset += 3 + descriptor[offset + 1]
            continue
        size = (0, 1, 2, 4)[prefix & 3]
        end = offset + 1 + size
        if end > len(descriptor):
            break
        tag = prefix & 0xFC
        if tag == 0x84:  # Report ID
            report_id = int.from_bytes(descriptor[offset + 1:end], "little")
        elif tag == 0xA4:  # Push global state
            stack.append(report_id)
        elif tag == 0xB4 and stack:  # Pop global state
            report_id = stack.pop()
        elif tag == 0x80:  # Input
            inputs.add(report_id)
        elif tag == 0xB0:  # Feature
            features.add(report_id)
        offset = end
    return inputs, features


def receiver_nodes(identity):
    for node in sorted(Path("/sys/class/hidraw").glob("hidraw*")):
        try:
            if f"HID_ID={identity}" in (node / "device/uevent").read_text(errors="replace").splitlines():
                yield node
        except OSError:
            continue


def mouse_receiver_nodes():
    for node in receiver_nodes(MOUSE_HID_ID):
        try:
            inputs, features = report_ids((node / "device/report_descriptor").read_bytes())
            if 0x03 in inputs and 0x04 in features:
                yield Path("/dev") / node.name
        except OSError:
            continue


def keyboard_receiver_nodes():
    for node in receiver_nodes(KEYBOARD_HID_ID):
        try:
            interface = (node / "device").resolve().parent / "bInterfaceNumber"
            if interface.read_text().strip() == "02":
                yield Path("/dev") / node.name
        except OSError:
            continue


def read_keyboard_status(node):
    # MonsGeek/Akko HID protocol §2.2, GET_DONGLE_STATUS (F7).
    request = bytearray(KEYBOARD_REPORT_SIZE)
    request[1] = 0xF7
    request[8] = 0x08  # Checksum for a command with no parameters.
    reply = bytearray(KEYBOARD_REPORT_SIZE)
    fd = os.open(node, os.O_RDWR)
    try:
        fcntl.ioctl(fd, SET_FEATURE, request)
        length = fcntl.ioctl(fd, GET_FEATURE, reply)
    finally:
        os.close(fd)
    if length < 10 or reply[1] > 1 or reply[3] != 0 or reply[5] != 1 or reply[7] != 1:
        return UNKNOWN, False
    # An empty cache after the receiver powers up also reports zero.
    percent = reply[2] if 1 <= reply[2] <= 100 else UNKNOWN
    return percent, reply[4] == 1


def decode_mouse_status(report):
    # x3ctl/protocol.py, parse_status and StatusEvent.battery_percent.
    if len(report) < 5 or report[0] != 0x03:
        return None
    event = int.from_bytes(report[1:3], "little")
    if event == 0x4010:
        level = report[4]
        # 0x4010 carries a power status byte; 0x6000 only carries the level.
        charging = report[3] == 0
    elif event == 0x6000:
        level = int.from_bytes(report[3:5], "little")
        charging = False
    else:
        return None
    return (level * 10, charging) if 1 <= level <= 10 else None


class Battery(ServiceInterface):
    def __init__(self):
        super().__init__(BUS_NAME)
        self.percent = UNKNOWN
        self.charging = False
        self.keyboard_present = False
        self.keyboard_percent = UNKNOWN
        self.keyboard_charging = False

    @dbus_property(access=PropertyAccess.READ)
    def Percent(self) -> "i":
        return self.percent

    @dbus_property(access=PropertyAccess.READ)
    def Charging(self) -> "b":
        return self.charging

    @dbus_property(access=PropertyAccess.READ)
    def KeyboardPresent(self) -> "b":
        return self.keyboard_present

    @dbus_property(access=PropertyAccess.READ)
    def KeyboardPercent(self) -> "i":
        return self.keyboard_percent

    @dbus_property(access=PropertyAccess.READ)
    def KeyboardCharging(self) -> "b":
        return self.keyboard_charging

    def publish(self, percent, charging=False):
        if (percent, charging) != (self.percent, self.charging):
            self.percent = percent
            self.charging = charging
            self.emit_properties_changed({"Percent": percent, "Charging": charging})

    def publish_keyboard(self, present, percent, charging):
        current = (self.keyboard_present, self.keyboard_percent, self.keyboard_charging)
        if (present, percent, charging) != current:
            self.keyboard_present = present
            self.keyboard_percent = percent
            self.keyboard_charging = charging
            self.emit_properties_changed({
                "KeyboardPresent": present,
                "KeyboardPercent": percent,
                "KeyboardCharging": charging,
            })


async def watch_receiver(node, battery):
    fd = os.open(node, os.O_RDONLY | os.O_NONBLOCK)
    loop = asyncio.get_running_loop()
    disconnected = loop.create_future()
    expiry = None
    print(f"Listening for X3 battery reports on {node}", flush=True)

    def read_report():
        nonlocal expiry
        try:
            report = os.read(fd, 64)
        except BlockingIOError:
            return
        except OSError:
            report = b""
        if not report:
            loop.remove_reader(fd)
            disconnected.set_result(None)
            return
        status = decode_mouse_status(report)
        if status is not None:
            if expiry is not None:
                expiry.cancel()
            expiry = loop.call_later(BATTERY_TIMEOUT, battery.publish, UNKNOWN)
            battery.publish(*status)

    try:
        loop.add_reader(fd, read_report)
        await disconnected
    finally:
        loop.remove_reader(fd)
        os.close(fd)
        if expiry is not None:
            expiry.cancel()
        battery.publish(UNKNOWN)


async def monitor(battery):
    last_error = None
    while True:
        error = None
        for node in mouse_receiver_nodes():
            try:
                await watch_receiver(node, battery)
                break
            except OSError as exc:
                error = str(exc)
        if error and error != last_error:
            print(error, file=sys.stderr, flush=True)
        last_error = error
        await asyncio.sleep(RECONNECT_DELAY)


async def monitor_keyboard(battery):
    last_error = None
    while True:
        node = next(keyboard_receiver_nodes(), None)
        percent = UNKNOWN
        charging = False
        error = None
        if node is not None:
            try:
                percent, charging = await asyncio.to_thread(read_keyboard_status, node)
            except OSError as exc:
                error = str(exc)
        if error and error != last_error:
            print(f"Keyboard battery: {error}", file=sys.stderr, flush=True)
        last_error = error
        battery.publish_keyboard(node is not None, percent, charging)
        await asyncio.sleep(KEYBOARD_POLL_INTERVAL if percent != UNKNOWN else RECONNECT_DELAY)


async def main():
    bus = await MessageBus().connect()
    battery = Battery()
    bus.export(OBJECT_PATH, battery)
    if await bus.request_name(BUS_NAME, NameFlag.DO_NOT_QUEUE) != RequestNameReply.PRIMARY_OWNER:
        raise RuntimeError(f"Could not acquire D-Bus name {BUS_NAME}")
    await asyncio.gather(monitor(battery), monitor_keyboard(battery), bus.wait_for_disconnect())
    raise RuntimeError("Disconnected from the session bus")


if __name__ == "__main__":
    asyncio.run(main())
