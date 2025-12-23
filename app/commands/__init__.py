from .builtin_cmds import is_builtin_cmd, call_builtin_cmd, get_all_builtin_cmds, History
from .sys_cmds import is_sys_cmd, call_sys_cmd, get_all_sys_cmds
from ..utils import Command
from contextlib import ExitStack, redirect_stdout, redirect_stderr
import os
import sys


all_cmds = get_all_builtin_cmds() | get_all_sys_cmds()


def get_all_cmds() -> set:
    return all_cmds


def _call_cmd(cmd: Command):
    cmd_name = cmd.name
    if is_builtin_cmd(cmd_name):
        return call_builtin_cmd(cmd)
    if is_sys_cmd(cmd_name):
        return call_sys_cmd(cmd)
    print(f"{cmd_name}: not found")


def call_cmd(cmd):
    with ExitStack() as stack:
        redir = cmd.redirect_info
        if redir is not None:
            f = stack.enter_context(open(redir.fd_to, mode=redir.mode))
            if 1 in redir.fds:
                stack.enter_context(redirect_stdout(f))
            if 2 in redir.fds:
                stack.enter_context(redirect_stderr(f))
        _call_cmd(cmd)


def call_cmds(cmds: list[Command]):
    """
    ...cur_fd_read :cur_cmd: fd_write =pipe= fd_read :next_cmd:...
    """
    if not cmds:
        return
    n = len(cmds)
    if n == 1:
        call_cmd(cmds[0])
        return

    cur_fd_read = 0
    for i, cmd in enumerate(cmds, start=0):
        if i < n - 1:
            fd_pipe_read, fd_pipe_write = os.pipe()

        pid = os.fork()
        if pid == 0:  # subprocess
            if i > 0:
                os.dup2(cur_fd_read, 0)  # 0 -> cur_fd_read
                os.close(cur_fd_read)  # do read
            if i < n - 1:
                os.dup2(fd_pipe_write, 1)  # 1 -> fd_pipe_write
                os.close(fd_pipe_write)  # do write
            call_cmd(cmd)
            sys.exit(0)
        else:  # main process
            if i > 0:
                os.close(cur_fd_read)
            if i < n - 1:
                os.close(fd_pipe_write)
                cur_fd_read = fd_pipe_read

    for _ in range(n):
        os.wait()

