import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from threading import Event as Flag
from threading import Thread

from ..shared.hotkeys import KeyTaken
from ..shared.messages import text
from ..shared.tool import Event, Tool, Workbench

Listen = Callable[[str, int, Callable[[], bool]], Iterator[Event]]


@dataclass(frozen=True)
class Run:
    thread: Thread
    stopping: Flag


def start(tool: Tool, workbench: Workbench, listen: Listen, previous: Run | None) -> Run:
    stopping = Flag()
    thread = Thread(target=_work, args=(tool, workbench, listen, stopping, previous), daemon=True)
    thread.start()
    return Run(thread, stopping)


def press(press_button: Callable[[Workbench], None], workbench: Workbench, finished: Callable[[], None]) -> Thread:
    def work() -> None:
        press_button(workbench)
        finished()

    thread = Thread(target=_guard, args=(work, workbench, "app.buttonFailed"), daemon=True)
    thread.start()
    return thread


def log_path(workbench: Workbench) -> Path:
    return workbench.output.parent / "errors.log"


def _work(tool: Tool, workbench: Workbench, listen: Listen, stopping: Flag, previous: Run | None) -> None:
    if previous:
        previous.thread.join()
    if stopping.is_set():
        return
    workbench.show(text("app.starting"))
    _guard(lambda: tool.run(workbench, listen(workbench.key, tool.tick_ms, stopping.is_set)), workbench, "app.crashed")


def _guard(work: Callable[[], None], workbench: Workbench, failure: str) -> None:
    try:
        work()
    except KeyTaken:
        workbench.show_failure(text("app.keyTaken", key=workbench.key))
    except Exception:
        logging.exception("A tool stopped")
        workbench.show_failure(text(failure, path=Path(*log_path(workbench).resolve().parts[-2:])))
