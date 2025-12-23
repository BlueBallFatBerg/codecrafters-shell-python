import shlex
from pydantic import BaseModel, Field
from typing import Optional, Literal, Sequence


SPACE = " "
SINGLE_QUOTE = "'"
DOUBLE_QUOTE = '"'
BACKSLASH = "\\"
GT = ">"
LT = "<"
AND = "&"
OR = "|"


class Redirect(BaseModel):
    fd_to: Optional[int | str] = Field(default=None)
    fds: set[int] = Field(default={1})
    mode: Literal["w", "a"] = Field(default="w")

    @property
    def fd_out(self):
        return self.fd_to if 1 in self.fds else None

    @property
    def fd_err(self):
        return self.fd_to if 2 in self.fds else None



class Command(BaseModel):
    name: str = Field(default=...)
    args: Optional[Sequence] = Field(default_factory=tuple)
    redirect_info: Optional[Redirect] = Field(default=None)


def parse_input(target):
    splited = shlex.split(target, posix=True)
    if not splited:
        return None
    cmds = []
    cmd_parts = []
    redirect_info = None
    skip_flag = False
    for i, part in enumerate(splited, start=0):
        if skip_flag is True:
            skip_flag = False
            continue
        if part == OR:
            cmds.append(parse_cmd(cmd_parts, pipe=True))
            cmd_parts = []
        elif GT in part:
            if i < len(splited) - 1:
                dest = splited[i + 1]
                redirect_info = parse_redirect(part, dest)
                skip_flag = True
            else:
                redirect_info = parse_redirect(part)
        else:
            cmd_parts.append(part)

    last_cmd = parse_cmd(cmd_parts, redirect_info=redirect_info)
    cmds.append(last_cmd)
    # print("cmds", cmds)
    return cmds


def parse_cmd(cmd_parts: list[str], pipe: bool = False, redirect_info: Optional[Redirect] = None) -> Command:
    assert pipe is False or redirect_info is None

    cmd_name = cmd_parts[0]
    redirect_info = None if pipe is True else redirect_info
    if len(cmd_parts) == 1:
        return Command(name=cmd_name, redirect_info=redirect_info)

    args = tuple(cmd_parts[1:])
    return Command(name=cmd_name, args=args, redirect_info=redirect_info)


def parse_redirect(part: str, dest: Optional[int | str] = None) -> Redirect:
    """
    pos_1>&pos_2
    pos_1> dest
    pos_1>&pos_2 dest
    """
    pos_1 = part[0] if part[0].isdigit() else 1
    pos_2 = part[-1] if part[-1].isdigit() else pos_1
    assert pos_2 is not None or dest is not None
    fd_to = dest if dest else pos_2
    fds = set([pos_1, pos_2])
    mode = "a" if 2 * GT in part else "w"
    return Redirect(fd_to=fd_to, fds=fds, mode=mode)
