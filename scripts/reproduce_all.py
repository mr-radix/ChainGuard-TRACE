"""Single-entry reproduction runner for ChainGuard-TRACE (E0 through E15 + test suite)."""

import subprocess
import sys

SCRIPTS = [
    "scripts/run_e0_data_audit.py",
    "scripts/run_phase2_baselines.py",
    "scripts/run_phase3_graph_temporal.py",
    "scripts/run_phase4_reliability.py",
    "scripts/run_phase5_explain_heuristics_actors.py",
    "scripts/run_phase6_reporting.py",
    "scripts/run_phase7_e15_robustness.py",
]


def main() -> None:
    py = sys.executable
    for script in SCRIPTS:
        print(f"\n[reproduce_all] Running {script}...")
        subprocess.run([py, script], check=True)
    print("\n[reproduce_all] Running pytest suite...")
    subprocess.run([py, "-m", "pytest", "tests/", "-q"], check=True)
    print("\n[reproduce_all] Full reproduction completed successfully.")


if __name__ == "__main__":
    main()
