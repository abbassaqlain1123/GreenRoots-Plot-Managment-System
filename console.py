"""
console.py
Start the GreenRoots Allotment System with the text menu.
Run this file in PyCharm (or: python console.py).
"""

from menu import Menu
from sample_data import load_sample_data
from system import AllotmentSystem


def main():
    system = AllotmentSystem()
    load_sample_data(system)
    Menu(system).run()


if __name__ == "__main__":
    main()
