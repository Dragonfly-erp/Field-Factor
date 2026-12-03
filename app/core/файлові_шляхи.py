"""Файлові шляхи для збереження і читання доказів на підтримуваних ОС."""
import os
from pathlib import Path


def системний_шлях(шлях):
    """Win32 потребує розширеної адреси для довгих шляхів, зокрема обох аргументів replace."""
    шлях = Path(шлях)
    if os.name != "nt":
        return шлях
    адреса = os.path.abspath(шлях)
    if адреса.startswith("\\\\?\\"):
        return Path(адреса)
    if адреса.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + адреса[2:])
    return Path("\\\\?\\" + адреса)
