"""
main.py
GreenRoots Allotment System - CPS7002 Assessment 2
Author: Saqlain Abbas

Start the GreenRoots Allotment System with the window (GUI).
Run this file in PyCharm (or: python main.py).

To use the text menu instead, run console.py (python console.py).
"""

from gui import start_gui
from sample_data import load_sample_data
from system import AllotmentSystem


def main():
    system = AllotmentSystem()
    load_sample_data(system)
    start_gui(system)


if __name__ == "__main__":
    main()
