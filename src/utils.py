import os
from typing import List


def ensure_dirs(dir_paths: List[str]) -> None:
    for p in dir_paths:
        os.makedirs(p, exist_ok=True)
