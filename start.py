"""One-command PC start: python start.py  (free, local, no key needed)"""
import os, sys
os.environ.setdefault("FORWARDFORGE_FREE", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forwardforge.cli import main
if __name__ == "__main__":
    main(sys.argv[1:] or ["serve"])
