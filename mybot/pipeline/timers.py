import asyncio


class TimerBox:

    def __init__(self, limit=10):

        self.limit = limit

        self.tasks = set()

    def start(self, seconds, callback):

        if len(self.tasks) >= self.limit:

            return False

        async def run():

            await asyncio.sleep(seconds)

            await callback()

        task = asyncio.create_task(run())

        self.tasks.add(task)

        task.add_done_callback(self.tasks.discard)

        return True

    def cancel_all(self):

        for task in list(self.tasks):

            task.cancel()
