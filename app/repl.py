import threading
from pydantic import Field, PrivateAttr, BaseModel
from enum import Enum
from typing import Optional
import signal
from .utils import Command, parse_input
from .exception import CommandNotFoundException, ExitException
from .commands import call_cmds, get_all_cmds, History
from .completion import Completer
# import gnureadline as readline
import readline
import traceback
import os
import atexit


class REPLStats(Enum):
    IDLE = "idle"
    RUNNING = "running"
    TERMINATING = "terminating"
    TERMINATED = "terminated"


class REPL(BaseModel):
    prompt: str = Field(default="$ ")
    status: REPLStats = Field(default=REPLStats.IDLE)
    completer: Optional[Completer] = Field(default=None)
    histfile: Optional[str] = Field(default=None)

    _worker_thread: Optional[threading.Thread] = PrivateAttr(default=None)
    _terminate_event: threading.Event = PrivateAttr(default_factory=threading.Event)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.completer = Completer(namespace=list(get_all_cmds()))
        self.histfile = os.getenv("HISTFILE")

        # self._terminate_event.clear()
        # self._worker_thread = threading.Thread(target=self._run)

        signal.signal(signal.SIGINT, self.stop)  # def handler(signum, frame):

    def __del__(self):
        self.stop()

    def start(self):
        # self._worker_thread.start()
        self._run()

    def stop(self):
        self.status = REPLStats.TERMINATING
        self._terminate_event.set()
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join()

    def _worker_init(self):
        readline.set_completer(self.completer.complete)
        if "libedit" in getattr(readline, "__doc__", ""):
            readline.parse_and_bind("bind ^I rl_complete")  # macOS
        else:
            readline.parse_and_bind("tab: complete")        # Linux/GNU
        readline.set_auto_history(False)
        # readline.read_history_file(self.histfile)
        # if os.getenv("HISTCONTROL"):
        #     del os.environ["HISTCONTROL"]
        if self.histfile:
            History.read_history(self.histfile)
            atexit.register(History.edit_history, self.histfile, "w")

    def _run(self):
        self._worker_init()
        self.status = REPLStats.RUNNING

        while not self._terminate_event.is_set():
            cmds = self.read()
            if cmds is None:
                continue
            self.eval(cmds)

        self.status = REPLStats.TERMINATED

    def read(self):
        """REPL: read"""
        raw = input(self.prompt)
        if not raw:
            return None
        readline.add_history(raw)
        return parse_input(raw)

    def eval(self, cmds: list[Command]):
        """REPL: eval"""
        try:
            call_cmds(cmds)
        except CommandNotFoundException as e:
            print(f"{e}: not found")
        except ExitException:
            self.status = REPLStats.TERMINATING
            self._terminate_event.set()
        except Exception:
            print(traceback.format_exc(), end="")
