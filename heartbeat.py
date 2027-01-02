from bleak import BleakClient
import asyncio


address = "20CCB169-95EC-C569-07F5-D0E9D526CEFC"

async def main(address=address):
    async with BleakClient(address) as client:
        # for service in client.services:
        #     for char in service.characteristics:
        #         print(char.uuid, char.properties)

        while client.is_connected:
            await client.read_gatt_char("0000ae10-0000-1000-8000-00805f9b34fb") # ping, given uuid

asyncio.run(main())