import asyncio
import struct


AUDIO_HEADER = struct.Struct("<II")


class Channel:

    def __init__(self, websocket):

        self.websocket = websocket

        self.lock = asyncio.Lock()

    async def send_json(self, payload):

        async with self.lock:

            await self.websocket.send_json(payload)

    async def send_audio(self, turn_id, sample_rate, pcm):

        async with self.lock:

            await self.websocket.send_bytes(AUDIO_HEADER.pack(turn_id, sample_rate) + pcm)
