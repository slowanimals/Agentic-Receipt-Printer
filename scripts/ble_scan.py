import asyncio
from bleak import BleakScanner

# script for finding mac address of mx01
async def main():
    devices = await BleakScanner.discover(timeout=15)
    for device in devices:
        print(device.name, device.address)
    return

asyncio.run(main())