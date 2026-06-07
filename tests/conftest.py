"""
Pytest path setup.

The unit-tested modules (safety, context, intent_classifier) are pure-Python /
scikit-learn and have no Windows dependencies. We import them as leaf modules so
the test suite runs on CI / any OS without pulling in src/backend/__init__.py
(which imports the Windows-only services package).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _sub in ("src/backend/core", "src/backend/learning"):
    _p = str(ROOT / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)
