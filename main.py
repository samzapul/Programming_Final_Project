"""
main.py
-------
Root launcher for ClassMind.

Run this file from the project root directory:
    python main.py

Or open it directly in PyCharm and click Run.
"""

import sys
import os

# Ensure src/ is importable regardless of working directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from app import main

if __name__ == "__main__":
    main()
