"""Where settings, the cache and debug files live: next to the .exe when packaged, otherwise
next to these scripts."""
import os
import sys

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
