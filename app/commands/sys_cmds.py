from ..utils import get_env_paths, is_execuable, Command, get_files
import subprocess
from pathlib import Path
import sys


sys_cmds = {}


def register_sys_cmds():
    def _check_and_register_file(f: Path):
        if is_execuable(f):
            sys_cmds[f.name] = f

    for path in get_env_paths():
        if path.is_file():
            _check_and_register_file(path)
        elif path.is_dir():
            for item in get_files(path):
                _check_and_register_file(item)


register_sys_cmds()


def is_sys_cmd(cmd_name: str):
    return cmd_name in sys_cmds


def get_sys_cmd_path(cmd_name: str):
    if not is_sys_cmd(cmd_name):
        return
    return sys_cmds[cmd_name]


def get_all_sys_cmds():
    return set(sys_cmds.keys())


def call_sys_cmd(cmd: Command):
    cmd_name = cmd.name
    if not is_sys_cmd(cmd_name):
        return
    subprocess.run([cmd_name, *cmd.args], stdout=sys.stdout, stderr=sys.stderr)
