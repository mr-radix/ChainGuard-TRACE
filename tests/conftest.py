import os
import sys

# Ensure local test tree directory and repository root are on sys.path so plain pytest works without PYTHONPATH=.
TEST_DIR = os.path.abspath(os.path.dirname(__file__))
PARENT_DIR = os.path.abspath(os.path.join(TEST_DIR, ".."))
REPO_ROOT = os.path.abspath(os.path.join(TEST_DIR, "../.." if os.path.exists(os.path.join(TEST_DIR, "../../src")) else ".."))

for p in [PARENT_DIR, REPO_ROOT]:
    if p not in sys.path:
        sys.path.insert(0, p)
