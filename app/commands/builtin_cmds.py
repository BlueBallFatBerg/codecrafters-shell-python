from ..exception import ExitException, CommandNotFoundException
from typing import ClassVar
from .sys_cmds import is_sys_cmd, get_sys_cmd_path
from pathlib import Path
import os
from ..utils import Command
from pydantic import BaseModel
from abc import abstractmethod
import readline


builtin_cmds = {}


def register(cls):
    cmd_name = getattr(cls, "name")
    if cmd_name not in builtin_cmds:
        builtin_cmds[cmd_name] = cls()
    return cls


def is_builtin_cmd(cmd_name: str):
    return cmd_name in builtin_cmds


def get_builtin_cmd(cmd_name: str):
    if not is_builtin_cmd(cmd_name):
        raise CommandNotFoundException(cmd_name)
    return builtin_cmds[cmd_name]


def get_all_builtin_cmds():
    return set(builtin_cmds.keys())


def call_builtin_cmd(cmd: Command):
    cmd_name = cmd.name
    if not is_builtin_cmd(cmd_name):
        raise CommandNotFoundException(cmd_name)
    get_builtin_cmd(cmd_name)(*cmd.args)


class BaseCommand(BaseModel):
    name: ClassVar[str] = "base_command"

    @abstractmethod
    def __call__(self, *args, **kwargs):
        pass


@register
class Echo(BaseCommand):
    name: ClassVar[str] = "echo"

    def __call__(self, *args, **kwargs):
        print(" ".join(args))


@register
class Exit(BaseCommand):
    name: ClassVar[str] = "exit"

    def __call__(self, *args, **kwargs):
        raise ExitException


@register
class Q(BaseCommand):
    name: ClassVar[str] = "q"

    def __call__(self, *args, **kwargs):
        raise ExitException


@register
class Type(BaseCommand):
    name: ClassVar[str] = "type"

    def __call__(self, *args, **kwargs):
        # if not args and not kwargs:
        #     raise ...
        cmd_name = args[0]
        if is_builtin_cmd(cmd_name):
            print(f"{cmd_name} is a shell builtin")
            return
        if is_sys_cmd(cmd_name):
            path = get_sys_cmd_path(cmd_name)
            print(f"{cmd_name} is {str(path)}")
            return
        raise CommandNotFoundException(cmd_name)


@register
class Pwd(BaseCommand):
    name: ClassVar[str] = "pwd"

    def __call__(self, *args, **kwargs):
        print(f"{os.getcwd()}")


@register
class Cd(BaseCommand):
    name: ClassVar[str] = "cd"

    def __call__(self, *args, **kwargs):
        try:
            dest = Path(args[0]) if args else Path.home()
            os.chdir(dest.expanduser())  # expanduser只处理路径开头的~
        except FileNotFoundError:
            print(f"{self.name}: {dest}: No such file or directory")


@register
class History(BaseCommand):
    name: ClassVar[str] = "history"

    def __call__(self, *args, **kwargs):
        try:
            if len(args) >= 2:
                path = Path(args[1])
                match args[0]:
                    case "-r":
                        # readline.read_history_file(str(path))  # OSError: [Errno 22] Invalid argument
                        History.read_history(path)
                        return
                    case "-w":
                        # readline.write_history_file(str(path))
                        History.edit_history(path, mode="w")
                        readline.clear_history()
                        return
                    case "-a":
                        # readline.append_history_file(str(path))
                        History.edit_history(path, mode="a")
                        readline.clear_history()
                        return
            limit = int(args[0]) if args and args[0].isdigit() else 0
            for i, item in History.iter_history(limit=limit):
                print(i, item)
        except Exception as e:
            print("history Exception:", e)
            return

    @staticmethod
    def read_history(path: Path | str):
        path = Path(path)
        if path.exists():
            with open(path, mode="r") as f:
                for line in f:
                    line = line.strip()
                    readline.add_history(line)

    @staticmethod
    def edit_history(path: Path | str, mode: str = "w"):
        with open(path, mode=mode) as f:
            for _, item in History.iter_history():
                f.write(item + "\n")

    @staticmethod
    def iter_history(limit: int = 0):
        n = readline.get_current_history_length()
        start = n + 1 - limit if 0 < limit < n + 1 else 1
        for i in range(start, n + 1):
            yield i, readline.get_history_item(i)


