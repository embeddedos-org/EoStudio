#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
# Comprehensive world-class test runner for EoStudio

import os
import sys
import subprocess

# pytest's exit code when it collects no tests
NO_TESTS_COLLECTED = 5

def run_pytest(*paths):
    cmd = [sys.executable, "-m", "pytest", *paths]
    print(f"Executing: {' '.join(cmd)}", flush=True)
    res = subprocess.run(cmd)
    if res.returncode == NO_TESTS_COLLECTED:
        print(f"NOT RUN: no tests in {', '.join(paths)}")
        return True
    return res.returncode == 0

def main():
    print("==============================================================")
    print("Starting Comprehensive Test Suite for EoStudio")
    print("Including: Unit, Functional, Performance, and Simulation tests")
    print("==============================================================")
    
    # 1. Run standard unit tests
    print("\n[1/4] Running Unit Tests...")
    unit_ok = run_pytest("tests/unit", "tests/integration")
    
    # 2. Run functional tests
    print("\n[2/4] Running Functional Integration Tests...")
    func_ok = run_pytest("tests/functional")
    
    # 3. Run performance tests
    print("\n[3/4] Running Performance Benchmark Tests...")
    perf_ok = run_pytest("tests/performance")
    
    # 4. Run emulation/simulation tests
    print("\n[4/4] Running Emulation/Simulation Tests...")
    sim_ok = run_pytest("tests/simulation")
    
    all_ok = unit_ok and func_ok and perf_ok and sim_ok
    if all_ok:
        print("\n==============================================================")
        print("ALL COLLECTED TESTS PASSED.")
        print("==============================================================")
        sys.exit(0)
    else:
        print("\n==============================================================")
        print("SOME TEST SUITES FAILED. PLEASE CHECK THE LOGS ABOVE.")
        print("==============================================================")
        sys.exit(1)

if __name__ == '__main__':
    main()
