#!/usr/bin/env python3
"""
YouTube View Bot - Unified Launcher
====================================

This script is the main entry point for the YouTube View Bot.
It operates in two modes:
1. GUI Mode (Default): Launches the graphical interface if no arguments are provided.
2. CLI Mode: Runs the command-line interface if arguments are passed.

Usage:
    python run.py                  # Launch GUI
    python run.py --help           # Show CLI help
    python run.py <url> [options]  # Run in CLI mode
"""

import sys
import subprocess
import argparse
from pathlib import Path
from typing import Optional

# Import core bot modules conditionally in functions to avoid overhead/errors

def check_and_install_gui_dependencies():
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
        print(f"Installing missing packages for GUI: {', '.join(missing)}")
        try:
            subprocess.check_call([
                sys.executable, '-m', 'pip', 'install', '--quiet'
            ] + missing)
            print("Dependencies installed successfully!")
        except Exception as e:
            print(f"Failed to install dependencies: {e}")
            print("Please install them manually: pip install " + " ".join(missing))
            sys.exit(1)


def run_gui():
    """Launch the GUI application."""
    print("=" * 50)
    print("YouTube View Bot - GUI Edition")
    print("=" * 50)
    print()
    
    # Check dependencies
    print("Checking GUI dependencies...")
    check_and_install_gui_dependencies()
    
    # Launch app
    print("Launching application...")
    print()
    
    try:
        from gui.app import run_app
        run_app()
    except Exception as e:
        print(f"Error launching GUI: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to exit...")


def run_cli():
    """Run the command-line interface."""
    from bot.engine import YouTubeViewBot, ViewResult
    from bot.humanizer.timing import RandomTimer
    from bot.config import config
    
    def parse_duration(duration_str: str) -> int:
        """Parse duration string (seconds or HH:MM:SS format)."""
        timer = RandomTimer()
        
        if ':' in duration_str:
            return timer.parse_duration(duration_str)
        
        try:
            return int(duration_str)
        except ValueError:
            print(f"Invalid duration: {duration_str}")
            sys.exit(1)

    def progress_callback(result: ViewResult, current: int, total: int):
        """Print progress after each view."""
        status = "✓" if result.success else "✗"
        print(f"\n{status} View {current}/{total} completed")
        print(f"   Watch time: {result.watch_time:.0f}s")
        print(f"   Proxy: {result.proxy_used}")
        print(f"   Traffic source: {result.traffic_source}")
        if result.error:
            print(f"   Error: {result.error}")

    parser = argparse.ArgumentParser(
        description="YouTube View Bot - Stealthy view generation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Launch GUI
  python run.py

  # CLI: Single view, 60 seconds
  python run.py https://youtube.com/watch?v=VIDEO_ID

  # CLI: 10 views, 2 minutes each, headless mode
  python run.py https://youtube.com/watch?v=VIDEO_ID -d 120 -n 10 --headless
  
  # CLI: Run using settings from .env (if TARGET_URL is set)
  python run.py --cli
        """
    )
    
    parser.add_argument(
        'video_url',
        nargs='?',
        help='YouTube video URL (optional if set in .env)'
    )
    
    parser.add_argument(
        '-d', '--duration',
        default='60',
        help='Watch duration in seconds or HH:MM:SS format (default: 60)'
    )
    
    parser.add_argument(
        '-n', '--views',
        type=int,
        default=1,
        help='Number of views to generate (default: 1)'
    )
    
    parser.add_argument(
        '-t', '--title',
        default=None,
        help='Video title (helps with YouTube search simulation)'
    )
    
    parser.add_argument(
        '--headless',
        action='store_true',
        help='Run browser in headless mode (invisible)'
    )
    
    parser.add_argument(
        '--no-proxy',
        action='store_true',
        help='Disable proxy rotation'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Logging level (default: INFO)'
    )
    
    parser.add_argument(
        '--cli',
        action='store_true',
        help='Force CLI mode (useful when running with defaults from .env)'
    )
    
    args = parser.parse_args()
    
    # Parse duration
    watch_duration = parse_duration(args.duration)
    
    # Determine Video URL
    video_url = args.video_url or config.TARGET_URL
    
    if not video_url:
        print("Error: No video URL provided.")
        print("Please provide it as an argument or set TARGET_URL in .env")
        print("Or run without arguments to launch the GUI.")
        sys.exit(1)
    
    # Print configuration
    print("=" * 50)
    print("YouTube View Bot v2.0 - CLI Mode")
    print("=" * 50)
    print(f"Video URL: {video_url}")
    print(f"Watch duration: {watch_duration}s (±variance)")
    print(f"Target views: {args.views}")
    print(f"Headless mode: {args.headless}")
    print(f"Using proxies: {not args.no_proxy}")
    print("=" * 50)
    
    # Confirm
    if args.views > 5:
        response = input(f"\nRun {args.views} views? (y/N): ")
        if response.lower() != 'y':
            print("Cancelled.")
            sys.exit(0)
    
    # Initialize bot
    bot = YouTubeViewBot(log_level=args.log_level)
    
    # Run campaign
    print(f"\nStarting campaign...")
    
    if args.views == 1:
        # Single view
        result = bot.view_video(
            video_url=video_url,
            watch_duration=watch_duration,
            video_title=args.title,
            use_proxy=not args.no_proxy,
            headless=args.headless
        )
        progress_callback(result, 1, 1)
    else:
        # Multiple views
        stats = bot.run_campaign(
            video_url=video_url,
            watch_duration=watch_duration,
            num_views=args.views,
            video_title=args.title,
            use_proxy=not args.no_proxy,
            headless=args.headless,
            callback=progress_callback
        )
        
        # Print summary
        print("\n" + "=" * 50)
        print("Campaign Summary")
        print("=" * 50)
        print(f"Total views: {stats['total_views']}")
        print(f"Successful: {stats['successful_views']}")
        print(f"Failed: {stats['failed_views']}")
        print(f"Success rate: {stats['success_rate']:.1f}%")
        print(f"Total watch time: {stats['total_watch_time']:.0f}s")
        print(f"Average watch time: {stats['avg_watch_time']:.0f}s")
    
    print("\nDone!")


def main():
    """Main entry point."""
    # If no arguments provided (len 1), launch GUI
    if len(sys.argv) == 1:
        run_gui()
    else:
        # Otherwise run CLI (argparse will handle --help etc)
        run_cli()


if __name__ == '__main__':
    main()
