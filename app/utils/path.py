from pathlib import Path
import os


PATH = os.getenv("PATH")


def get_env_paths():
    return [Path(path) for path in PATH.split(":")]


def get_files(folder_path):
    folder = Path(folder_path)
    if not folder.is_dir():
        return
    for item in folder.iterdir():
        try:
            if item.is_file():
                yield item 
        except PermissionError:
            continue


def is_execuable(file_path):
    return os.access(file_path, os.X_OK)
