"""Shared pytest fixtures and path setup for the study_all test suite."""

import os
import sys

# Ensure repository root (where the modules under test live) is importable
# regardless of where pytest is invoked from.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
