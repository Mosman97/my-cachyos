# SPDX-License-Identifier: MIT
"""Read Attack Shark X3 status reports and publish its battery level on D-Bus."""

import asyncio
import os
from pathlib import Path
import sys

from dbus_next.aio import MessageBus
from dbus_next.constants import NameFlag, PropertyAccess, RequestNameReply
from dbus_next.service import ServiceInterface, dbus_property


BUS_NAME = "io.github.attackshark.X3Battery"
OBJECT_PATH = "/io/github/attackshark/X3Battery"
HID_ID = (0x0003, 0x1D57, 0xFA60)
UNKNOWN = -1
# The receiver normally sends a battery report every few seconds.
BATTERY_TIMEOUT = 18
RECONNECT_DELAY = 3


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


def receiver_nodes():
    for node in sorted(Path("/sys/class/hidraw").glob("hidraw*")):
        try:
            device = node / "device"
            for line in (device / "uevent").read_text(errors="replace").splitlines():
                if line.startswith("HID_ID="):
                    identity = tuple(int(field, 16) for field in line[7:].split(":"))
                    if identity == HID_ID:
                        inputs, features = report_ids((device / "report_descriptor").read_bytes())
                        if 0x03 in inputs and 0x04 in features:
                            yield Path("/dev") / node.name
                    break
        except (OSError, ValueError):
            continue


def decode_battery(report):
    # x3ctl/protocol.py, parse_status and StatusEvent.battery_percent.
    if len(report) < 5 or report[0] != 0x03:
        return None
    event = int.from_bytes(report[1:3], "little")
    if event == 0x4010:
        level = report[4]
    elif event == 0x6000:
        level = int.from_bytes(report[3:5], "little")
    else:
        return None
    return level * 10 if 1 <= level <= 10 else None


class Battery(ServiceInterface):
    def __init__(self):
        super().__init__(BUS_NAME)
        self.percent = UNKNOWN

    @dbus_property(access=PropertyAccess.READ)
    def Percent(self) -> "i":
        return self.percent

    def publish(self, percent):
        if percent != self.percent:
            self.percent = percent
            self.emit_properties_changed({"Percent": percent})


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
        percent = decode_battery(report)
        if percent is not None:
            if expiry is not None:
                expiry.cancel()
            expiry = loop.call_later(BATTERY_TIMEOUT, battery.publish, UNKNOWN)
            battery.publish(percent)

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
        for node in receiver_nodes():
            try:
                await watch_receiver(node, battery)
                break
            except OSError as exc:
                error = str(exc)
        if error and error != last_error:
            print(error, file=sys.stderr, flush=True)
        last_error = error
        await asyncio.sleep(RECONNECT_DELAY)


async def main():
    bus = await MessageBus().connect()
    battery = Battery()
    bus.export(OBJECT_PATH, battery)
    if await bus.request_name(BUS_NAME, NameFlag.DO_NOT_QUEUE) != RequestNameReply.PRIMARY_OWNER:
        raise RuntimeError(f"Could not acquire D-Bus name {BUS_NAME}")
    await asyncio.gather(monitor(battery), bus.wait_for_disconnect())
    raise RuntimeError("Disconnected from the session bus")


if __name__ == "__main__":
    asyncio.run(main())
