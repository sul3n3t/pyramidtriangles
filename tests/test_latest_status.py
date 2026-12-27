import time
from queue import Queue
from threading import Event, Thread

from pyramidtriangles.messages import Status
from pyramidtriangles.web import LatestStatus


def make_status(show):
    return Status(
        show=show,
        show_start_time=time.perf_counter(),
        max_show_time=60,
        brightness_scale=1.0,
        speed_scale=1.0,
        knobs=[],
    )


class PausingQueue(Queue):
    """Pauses the first thread that takes an update, before the thread can do anything with it."""

    def __init__(self):
        super().__init__()
        self.taken = Event()
        self.resume = Event()

    def get_nowait(self):
        update = super().get_nowait()
        if not self.taken.is_set():
            self.taken.set()
            self.resume.wait(5)
        return update


def test_requests_at_the_same_time_keep_the_newest_status():
    queue = PausingQueue()
    queue.put(make_status('Old'))
    queue.put(make_status('New'))
    status = LatestStatus(queue)

    first, second = Thread(target=status.latest), Thread(target=status.latest)
    first.start()
    assert queue.taken.wait(5)
    second.start()
    second.join(0.1)  # enough to take the newer update, unless it has to wait for the first thread
    queue.resume.set()
    first.join(5)
    second.join(5)

    assert status.latest().show == 'New'
