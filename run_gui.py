#!/usr/bin/env python3
"""
YouTube View Bot - GUI Launcher
================================

This script launches the graphical user interface for the YouTube View Bot.
It handles package installation and provides a modern credential management system.

Usage:
    python run_gui.py
"""

import sys
import subprocess
from pathlib import Path


def check_and_install_dependencies():
    """Check and install required GUI dependencies."""
    required_packages = [
        ('customtkinter', 'customtkinter'),
        ('ttkbootstrap', 'ttkbootstrap'),
        ('PIL', 'Pillow'),
    ]
    
    missing = []
    
    for import_name, package_name in required_packages:
        try:
            __import__(import_name)
        except ImportError:
            missing.append(package_name)
    
    if missing:
        print(f"Installing missing packages: {', '.join(missing)}")
        subprocess.check_call([
            sys.executable, '-m', 'pip', 'install', '--quiet'
        ] + missing)
        print("Dependencies installed successfully!")


def main():
    """Main entry point for GUI."""
    print("=" * 50)
    print("YouTube View Bot - GUI Edition")
    print("=" * 50)
    print()
    
    # Check dependencies
    print("Checking dependencies...")
    check_and_install_dependencies()
    
    # Launch app
    print("Launching application...")
    print()
    
    from gui.app import run_app
    run_app()


if __name__ == "__main__":
    main()
