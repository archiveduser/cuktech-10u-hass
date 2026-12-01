"""Live test: set CUKTECH_ADDRESS and CUKTECH_TOKEN, run unittest discover -s tests -v."""

import asyncio
import os
import unittest
from unittest.mock import patch


@unittest.skipUnless(
    os.getenv("CUKTECH_ADDRESS") and os.getenv("CUKTECH_TOKEN"),
    "requires local charger address and token",
)
class LocalPowerTest(unittest.IsolatedAsyncioTestCase):
    async def test_read_ports(self):
        from bleak import BleakScanner
        from custom_components.cuktech_10u.client import Cuktech10UClient
        from custom_components.cuktech_10u.const import PORT_NAMES

        address = os.environ["CUKTECH_ADDRESS"]
        device = await BleakScanner.find_device_by_address(address, timeout=15)
        self.assertIsNotNone(device, "Charger did not advertise during local scan")
        stop = asyncio.Event()
        ports = {}
        authenticated = False

        def status(connected):
            nonlocal authenticated
            authenticated |= connected

        def update(reading):
            ports.update(reading.ports)
            if set(ports) == set(PORT_NAMES.values()):
                stop.set()

        client = Cuktech10UClient(
            None, address, os.environ["CUKTECH_TOKEN"], 0, update, status,
            lambda version: print(f"Firmware {version}", flush=True),
        )
        with patch.object(client, "_async_get_ble_device", return_value=device):
            try:
                await asyncio.wait_for(client._async_run_session(stop), timeout=60)
            except TimeoutError:
                self.fail(f"Read timed out (authenticated={authenticated}, ports={list(ports)})")
        self.assertTrue(authenticated)
        self.assertEqual(set(ports), set(PORT_NAMES.values()))
        for name, port in ports.items():
            print(f"{name}: {port.voltage_est_v} V, {port.current_est_a} A, {port.power_est_w} W")
