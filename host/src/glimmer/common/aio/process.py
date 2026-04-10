# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import asyncio.subprocess
import signal
from pathlib import Path

from glimmer.common import logging


class Process:
    """Wrapper around asyncio.subprocess to make things a little easier to manage"""

    _process: asyncio.subprocess.Process | None = None
    stop_signal: int = signal.SIGINT
    stdout = None
    stderr = None

    def __init__(self, program: str, args: list[str], *, stdout=None, stderr=None):
        super().__init__()
        self.program = program
        self.args = args
        self._stdout = stdout
        self._stderr = stderr
        self._log = logging.named("aio.process")

    async def start(self):
        assert self._process is None

        extra_log = {}
        if isinstance(self._stdout, Path):
            extra_log["stdout"] = str(self._stdout)
            self._stdout = self._stdout.open("w")
        if isinstance(self._stderr, Path):
            extra_log["stderr"] = str(self._stderr)
            self._stderr = self._stderr.open("w")

        try:
            self._process = await asyncio.create_subprocess_exec(
                self.program,
                *self.args,
                stdout=self._stdout,
                stderr=self._stderr,
            )
        except:
            self._close_streams()
            raise

        self._log = self._log.suffixed(f"{self.pid}", sep="@")

        log_args = " ".join(self.args)[:1024]
        self._log.success(f"started {self.program} {log_args}", **extra_log)

    async def run(self, *, input=None):
        if self._process is None:
            await self.start()

        assert self._process is not None

        try:
            self.stderr, self.stdout = await self._process.communicate(input=input)

        except asyncio.CancelledError:
            self._log.debug("run() task cancelled, stopping...")
            await self.stop()
            raise

        finally:
            self._log.debug(f"process exited with {self._process.returncode}")
            self._close_streams()

        return self._process.returncode

    def _close_streams(self):
        if self._stdout is not None and hasattr(self._stdout, "close"):
            _ = self._stdout.close()
        if self._stderr is not None and hasattr(self._stderr, "close"):
            _ = self._stderr.close()

    @property
    def running(self):
        return self._process is not None and self._process.returncode is None

    @property
    def pid(self):
        return self._process.pid if self._process is not None else None

    @property
    def returncode(self):
        return self._process.returncode if self._process is not None else None

    async def stop(self, timeout=5):  # noqa: ASYNC109
        """
        Attempts to gracefully shut down the process before forcibly killing it.
        """
        try:
            if self._process is not None and self._process.returncode is None:
                self._log.debug(f"attemping to stop process with {signal.Signals(self.stop_signal).name}...")
                try:
                    async with asyncio.timeout(timeout):
                        self._process.send_signal(self.stop_signal)
                        await self._process.communicate()
                        self._log.debug("process stopped gracefully")
                except TimeoutError:
                    logging.warning(
                        f"{self.program} ({self.pid}) did not stop gracefully within {timeout}s, killing..."
                    )
                    self._process.kill()
        finally:
            self._close_streams()
