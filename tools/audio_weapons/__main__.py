"""Bring the moments of the weapon clips to the game. The sounds are in the shots and reloads folders."""

import argparse

from .moments import write

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("command", choices=["moments"])
parser.parse_args()
write()
