import os
import subprocess
import wave
import winsound
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from queue import Queue
from threading import Lock, Thread

from .messages import text as message
from .recordings import trim_start

_WINDOWS_VOICE = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try { $voice.SelectVoiceByHints('Female', 'NotSet', 0, 'en-US') } catch { }
$voice.SetOutputToWaveFile($env:SPEECH_FILE)
$voice.Speak($env:SPEECH_TEXT)
$voice.Dispose()
"""
_QUIETLY = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
_LONGEST_SECONDS = 120


class Voice:
    def __init__(self, temporary: Path, saved: Path, script: Path | None, show: Callable[[str], None]) -> None:
        self._temporary = temporary
        self._saved = saved
        self._script = script
        self._show = show
        self._windows_lock = Lock()
        self._to_prepare: Queue[str] = Queue()
        self._to_say: Queue[str] = Queue()
        Thread(target=self._prepare_all, daemon=True).start()
        Thread(target=self._say_all, daemon=True).start()

    def prepare(self, text: str) -> None:
        self._to_prepare.put(text)

    def say(self, text: str) -> None:
        self._to_say.put(text)

    def _prepare_all(self) -> None:
        while True:
            text = self._to_prepare.get()
            self._record_with_windows(text)
            if self._script and not self._saved_recording(text).exists():
                self._record_with_script(self._script, text)

    def _say_all(self) -> None:
        while True:
            text = self._to_say.get()
            saved = self._saved_recording(text)
            recording = saved if self._script and saved.exists() else self._record_with_windows(text)
            if recording:
                play(recording)

    def _record_with_windows(self, text: str) -> Path | None:
        recording = self._temporary / f"{text}.wav"
        with self._windows_lock:
            if recording.exists():
                return recording
            unfinished = recording.with_suffix(".part")
            command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _WINDOWS_VOICE]
            speech = {"SPEECH_FILE": str(unfinished), "SPEECH_TEXT": text}
            if self._run(command, {**os.environ, **speech}, unfinished, recording):
                return recording
        self._show(message("voice.windowsFailed", text=text))
        return None

    def _record_with_script(self, script: Path, text: str) -> None:
        recording = self._saved_recording(text)
        recording.parent.mkdir(parents=True, exist_ok=True)
        unfinished = recording.with_suffix(".part")
        command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"]
        command += ["-File", str(script), "-Text", text, "-Output", str(unfinished.resolve())]
        if not self._run(command, None, unfinished, recording):
            self._show(message("voice.scriptFailed", script=script.name, text=text))

    def _run(self, command: list[str], environment: dict[str, str] | None, unfinished: Path, recording: Path) -> bool:
        try:
            subprocess.run(
                command,
                env=environment,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                check=True,
                timeout=_LONGEST_SECONDS,
                creationflags=_QUIETLY,
            )
            trim_start(unfinished)
            unfinished.replace(recording)
        except (OSError, EOFError, wave.Error, subprocess.SubprocessError):
            return False
        return True

    def _saved_recording(self, text: str) -> Path:
        return self._saved / f"{text}.wav"


def play(recording: Path) -> None:
    no_audio_device = RuntimeError
    with suppress(no_audio_device):
        winsound.PlaySound(str(recording), winsound.SND_FILENAME | winsound.SND_NODEFAULT)
