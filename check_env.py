"""Run first: python check_env.py — verifies Python version before installing."""
import sys
v = sys.version_info
if not ((3, 10) <= v[:2] <= (3, 13)):
    sys.exit(f"Python {v.major}.{v.minor} unsupported. Use 3.11 (3.10-3.13): py -3.13 -m venv venv")
print(f"Python {v.major}.{v.minor} OK")
