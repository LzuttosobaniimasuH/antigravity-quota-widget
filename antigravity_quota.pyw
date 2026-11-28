#!/usr/bin/env pythonw
"""
Antigravity Quota Monitor - Desktop Widget Launcher
Runs silently without command prompt console.
"""

import sys
import os

# Ensure current folder is in sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ui_widget import run

if __name__ == "__main__":
    run()
