#!/usr/bin/env python3
"""
Test runner for the YouTube Trending ETL pipeline tests.
"""
import sys
import unittest
from pathlib import Path
import argparse

def run_tests(test_type=None, verbose=False):
    """
    Run the test suite.
    
    Args:
        test_type (str): Type of tests to run ('unit', 'integration', or None for all)
        verbose (bool): Whether to enable verbose output
    """
    # Add the project root to the Python path
    project_root = Path(__file__).parent
    sys.path.insert(0, str(project_root))
    
    # Discover and run tests
    test_dirs = []
    
    if test_type is None or test_type == 'unit':
        test_dirs.append(str(project_root / 'tests' / 'unit'))
    if test_type is None or test_type == 'integration':
        test_dirs.append(str(project_root / 'tests' / 'integration'))
    
    if not test_dirs:
        print(f"No test directories found for type: {test_type}")
        return False
    
    # Configure test runner
    verbosity = 2 if verbose else 1
    test_loader = unittest.TestLoader()
    test_suite = unittest.TestSuite()
    
    # Load tests from each directory
    for test_dir in test_dirs:
        tests = test_loader.discover(test_dir, pattern='test_*.py')
        test_suite.addTests(tests)
    
    # Run the tests
    runner = unittest.TextTestRunner(verbosity=verbosity)
    result = runner.run(test_suite)
    
    # Return True if all tests passed, False otherwise
    return result.wasSuccessful()

def main():
    """Parse command line arguments and run tests."""
    parser = argparse.ArgumentParser(description='Run YouTube Trending ETL pipeline tests')
    parser.add_argument(
        '--type',
        choices=['unit', 'integration', 'all'],
        default='all',
        help='Type of tests to run (default: all)'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose output'
    )
    
    args = parser.parse_args()
    test_type = args.type if args.type != 'all' else None
    
    # Run the tests
    success = run_tests(test_type=test_type, verbose=args.verbose)
    
    # Exit with appropriate status code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
