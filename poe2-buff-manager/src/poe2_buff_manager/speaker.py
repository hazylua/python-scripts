import winsound
from contextlib import suppress
from queue import Queue
from threading import Thread


class Speaker:
    def __init__(self) -> None:
        self._waiting: Queue[bytes] = Queue()
        Thread(target=self._play_all, daemon=True).start()

    def play(self, sound: bytes) -> None:
        self._waiting.put(sound)

    def play_and_wait(self, sound: bytes) -> None:
        self.play(sound)
        self._waiting.join()

    def _play_all(self) -> None:
        no_audio_device = RuntimeError
        while True:
            sound = self._waiting.get()
            with suppress(no_audio_device):
                winsound.PlaySound(sound, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
            self._waiting.task_done()
