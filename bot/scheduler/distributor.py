"""
View Scheduler/Distributor - Spreads views over time for natural patterns.

This module provides:
1. Time-based view distribution
2. Natural traffic patterns (peak hours, off-hours)
3. Scheduled campaign execution
4. View rate limiting
"""

import time
import random
import threading
import math
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Callable
from enum import Enum
import heapq

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('scheduler')


class DistributionPattern(Enum):
    """View distribution patterns."""
    UNIFORM = "uniform"        # Evenly spread
    NATURAL = "natural"        # Simulates natural traffic (peaks during day)
    BURST = "burst"            # Quick bursts with gaps
    GRADUAL = "gradual"        # Starts slow, increases
    RANDOM = "random"          # Random intervals


@dataclass
class ScheduledTask:
    """A task scheduled for future execution."""
    scheduled_time: datetime
    video_url: str
    watch_duration: int
    video_title: Optional[str] = None
    use_proxy: bool = True
    headless: bool = None
    search_keywords: List[str] = field(default_factory=list)
    task_id: int = 0
    executed: bool = False
    
    def __lt__(self, other):
        """For heap comparison."""
        return self.scheduled_time < other.scheduled_time


class ViewScheduler:
    """
    Schedules views to be distributed over time.
    
    Features:
    - Multiple distribution patterns
    - Peak hour awareness
    - Rate limiting
    - Scheduled execution
    """
    
    # Peak hours (local time) for natural traffic simulation
    PEAK_HOURS = [12, 13, 18, 19, 20, 21, 22]  # Lunch and evening
    OFF_HOURS = [2, 3, 4, 5, 6]  # Late night/early morning
    
    # Default view rate limits
    DEFAULT_MIN_VIEWS_PER_HOUR = 5
    DEFAULT_MAX_VIEWS_PER_HOUR = 30
    
    def __init__(self):
        """Initialize view scheduler."""
        self._scheduled_tasks: List[ScheduledTask] = []
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._executor_thread: Optional[threading.Thread] = None
        self._results: List[Dict[str, Any]] = []
        
        # Load config
        self.min_views_per_hour = getattr(
            config, 'MIN_VIEWS_PER_HOUR', self.DEFAULT_MIN_VIEWS_PER_HOUR
        )
        self.max_views_per_hour = getattr(
            config, 'MAX_VIEWS_PER_HOUR', self.DEFAULT_MAX_VIEWS_PER_HOUR
        )
        
        logger.info("View scheduler initialized")
    
    def get_natural_multiplier(self, hour: int) -> float:
        """
        Get traffic multiplier based on hour of day.
        
        Args:
            hour: Hour in 24h format (0-23)
            
        Returns:
            Multiplier (0.1 to 1.5)
        """
        if hour in self.PEAK_HOURS:
            return random.uniform(1.2, 1.5)
        elif hour in self.OFF_HOURS:
            return random.uniform(0.1, 0.3)
        else:
            return random.uniform(0.6, 1.0)
    
    def calculate_distribution(
        self,
        num_views: int,
        duration_hours: float,
        pattern: DistributionPattern = DistributionPattern.NATURAL,
        start_time: datetime = None
    ) -> List[datetime]:
        """
        Calculate when each view should be executed.
        
        Args:
            num_views: Total number of views to distribute
            duration_hours: Time span to distribute views over
            pattern: Distribution pattern to use
            start_time: When to start (defaults to now)
            
        Returns:
            List of datetime objects for each view
        """
        start_time = start_time or datetime.now()
        end_time = start_time + timedelta(hours=duration_hours)
        total_seconds = duration_hours * 3600
        
        view_times = []
        
        if pattern == DistributionPattern.UNIFORM:
            # Evenly spaced with small variance
            interval = total_seconds / num_views
            for i in range(num_views):
                offset = interval * i + random.uniform(-interval/4, interval/4)
                view_time = start_time + timedelta(seconds=max(0, offset))
                view_times.append(view_time)
        
        elif pattern == DistributionPattern.NATURAL:
            # Distribute based on natural traffic patterns
            # Generate candidate times and weight by hour
            for _ in range(num_views):
                # Random time within range
                offset = random.uniform(0, total_seconds)
                candidate_time = start_time + timedelta(seconds=offset)
                
                # Accept/reject based on hour multiplier
                hour = candidate_time.hour
                multiplier = self.get_natural_multiplier(hour)
                
                if random.random() < multiplier:
                    view_times.append(candidate_time)
                else:
                    # Try again with adjustment towards peak hours
                    peak_hour = random.choice(self.PEAK_HOURS)
                    adjusted_time = candidate_time.replace(hour=peak_hour)
                    if start_time <= adjusted_time <= end_time:
                        view_times.append(adjusted_time)
                    else:
                        view_times.append(candidate_time)
            
            view_times.sort()
        
        elif pattern == DistributionPattern.BURST:
            # Clusters of views with gaps
            num_bursts = max(1, num_views // 5)
            views_per_burst = num_views // num_bursts
            
            for i in range(num_bursts):
                # Burst start time
                burst_offset = (total_seconds / num_bursts) * i
                burst_start = start_time + timedelta(seconds=burst_offset)
                
                # Views within burst (close together)
                for j in range(views_per_burst):
                    view_offset = random.uniform(0, 300)  # Within 5 minutes
                    view_times.append(burst_start + timedelta(seconds=view_offset))
            
            # Handle remaining views
            remaining = num_views - (num_bursts * views_per_burst)
            for _ in range(remaining):
                view_times.append(start_time + timedelta(seconds=random.uniform(0, total_seconds)))
            
            view_times.sort()
        
        elif pattern == DistributionPattern.GRADUAL:
            # Exponential increase over time
            for i in range(num_views):
                # More views towards the end
                progress = i / num_views
                weighted_progress = progress ** 2  # Quadratic
                offset = weighted_progress * total_seconds
                
                # Add some randomness
                offset += random.uniform(-total_seconds * 0.05, total_seconds * 0.05)
                view_times.append(start_time + timedelta(seconds=max(0, offset)))
            
            view_times.sort()
        
        elif pattern == DistributionPattern.RANDOM:
            # Completely random distribution
            for _ in range(num_views):
                offset = random.uniform(0, total_seconds)
                view_times.append(start_time + timedelta(seconds=offset))
            
            view_times.sort()
        
        return view_times
    
    def schedule_campaign(
        self,
        video_url: str,
        watch_duration: int,
        num_views: int,
        duration_hours: float,
        video_title: str = None,
        pattern: DistributionPattern = DistributionPattern.NATURAL,
        start_time: datetime = None,
        use_proxy: bool = True,
        headless: bool = None,
        search_keywords: List[str] = None
    ) -> List[ScheduledTask]:
        """
        Schedule a campaign with distributed views.
        
        Args:
            video_url: YouTube video URL
            watch_duration: Watch duration per view
            num_views: Total number of views
            duration_hours: Time span to distribute views
            video_title: Optional video title
            pattern: Distribution pattern
            start_time: When to start
            use_proxy: Use proxies
            headless: Headless mode
            search_keywords: Keywords for organic search
            
        Returns:
            List of scheduled tasks
        """
        # Calculate distribution times
        view_times = self.calculate_distribution(
            num_views, duration_hours, pattern, start_time
        )
        
        # Create tasks
        tasks = []
        for i, view_time in enumerate(view_times):
            task = ScheduledTask(
                scheduled_time=view_time,
                video_url=video_url,
                watch_duration=watch_duration,
                video_title=video_title,
                use_proxy=use_proxy,
                headless=headless,
                search_keywords=search_keywords or [],
                task_id=i + 1
            )
            tasks.append(task)
        
        with self._lock:
            self._scheduled_tasks.extend(tasks)
            # Sort by scheduled time
            self._scheduled_tasks.sort(key=lambda t: t.scheduled_time)
        
        logger.info(f"Scheduled {num_views} views over {duration_hours}h "
                   f"using {pattern.value} pattern")
        
        return tasks
    
    def get_pending_tasks(self) -> List[ScheduledTask]:
        """Get all pending (not executed) tasks."""
        with self._lock:
            return [t for t in self._scheduled_tasks if not t.executed]
    
    def get_next_task(self) -> Optional[ScheduledTask]:
        """Get the next task to execute (if due)."""
        now = datetime.now()
        
        with self._lock:
            for task in self._scheduled_tasks:
                if not task.executed and task.scheduled_time <= now:
                    return task
        
        return None
    
    def run_scheduled_campaign(
        self,
        progress_callback: Callable = None,
        execute_immediately: bool = False
    ) -> Dict[str, Any]:
        """
        Execute all scheduled tasks at their scheduled times.
        
        Args:
            progress_callback: Called after each task
            execute_immediately: If True, don't wait for scheduled times
            
        Returns:
            Campaign statistics
        """
        from ..engine import YouTubeViewBot
        
        logger.info(f"Starting scheduled campaign with {len(self.get_pending_tasks())} tasks")
        
        start_time = time.time()
        results = []
        
        while True:
            if self._stop_event.is_set():
                logger.info("Scheduled campaign stopped by user")
                break
            
            pending = self.get_pending_tasks()
            if not pending:
                break
            
            if execute_immediately:
                task = pending[0]
            else:
                # Check if any task is due
                task = self.get_next_task()
                
                if task is None:
                    # Calculate wait time to next task
                    next_task = pending[0]
                    wait_seconds = (next_task.scheduled_time - datetime.now()).total_seconds()
                    
                    if wait_seconds > 0:
                        logger.debug(f"Waiting {wait_seconds:.0f}s for next task")
                        # Wait in small increments to check for stop
                        for _ in range(int(wait_seconds)):
                            if self._stop_event.is_set():
                                break
                            time.sleep(1)
                        continue
                    else:
                        task = next_task
            
            # Execute task
            logger.info(f"Executing scheduled task {task.task_id}")
            
            try:
                bot = YouTubeViewBot()
                view_result = bot.view_video(
                    video_url=task.video_url,
                    watch_duration=task.watch_duration,
                    video_title=task.video_title,
                    use_proxy=task.use_proxy,
                    headless=task.headless,
                    search_keywords=task.search_keywords
                )
                
                result = {
                    'task_id': task.task_id,
                    'scheduled_time': task.scheduled_time.isoformat(),
                    'executed_time': datetime.now().isoformat(),
                    'success': view_result.success,
                    'watch_time': view_result.watch_time,
                    'error': view_result.error,
                }
                
                results.append(result)
                
                # Mark as executed
                task.executed = True
                
                # Callback
                if progress_callback:
                    try:
                        executed_count = len([t for t in self._scheduled_tasks if t.executed])
                        progress_callback(result, executed_count, len(self._scheduled_tasks))
                    except Exception as e:
                        logger.warning(f"Callback error: {e}")
                
            except Exception as e:
                logger.error(f"Task {task.task_id} failed: {e}")
                task.executed = True
                results.append({
                    'task_id': task.task_id,
                    'success': False,
                    'error': str(e)
                })
        
        # Calculate stats
        campaign_time = time.time() - start_time
        successful = [r for r in results if r.get('success')]
        
        stats = {
            'total_tasks': len(self._scheduled_tasks),
            'executed': len(results),
            'successful': len(successful),
            'failed': len(results) - len(successful),
            'success_rate': len(successful) / len(results) * 100 if results else 0,
            'total_time': campaign_time,
            'results': results,
        }
        
        logger.info(f"Scheduled campaign complete: {stats['successful']}/{stats['executed']} successful")
        
        return stats
    
    def start_background_execution(self, progress_callback: Callable = None) -> None:
        """Start executing scheduled tasks in background thread."""
        self._stop_event.clear()
        
        self._executor_thread = threading.Thread(
            target=self.run_scheduled_campaign,
            args=(progress_callback,),
            daemon=True
        )
        self._executor_thread.start()
        
        logger.info("Background scheduler started")
    
    def stop(self) -> None:
        """Stop background execution."""
        self._stop_event.set()
        
        if self._executor_thread and self._executor_thread.is_alive():
            self._executor_thread.join(timeout=5)
        
        logger.info("Scheduler stopped")
    
    def clear_schedule(self) -> None:
        """Clear all scheduled tasks."""
        with self._lock:
            self._scheduled_tasks = []
        
        logger.info("Schedule cleared")
    
    def get_schedule_preview(self) -> List[Dict[str, Any]]:
        """Get a preview of the schedule."""
        with self._lock:
            return [
                {
                    'task_id': t.task_id,
                    'scheduled_time': t.scheduled_time.isoformat(),
                    'video_url': t.video_url[:50] + '...',
                    'executed': t.executed,
                }
                for t in self._scheduled_tasks
            ]
    
    def get_views_per_hour_distribution(self) -> Dict[int, int]:
        """Get distribution of views per hour."""
        distribution = {h: 0 for h in range(24)}
        
        with self._lock:
            for task in self._scheduled_tasks:
                hour = task.scheduled_time.hour
                distribution[hour] += 1
        
        return distribution


def create_daily_schedule(
    video_url: str,
    daily_views: int,
    watch_duration: int = 60,
    days: int = 7,
    pattern: DistributionPattern = DistributionPattern.NATURAL
) -> ViewScheduler:
    """
    Convenience function to create a multi-day schedule.
    
    Args:
        video_url: YouTube video URL
        daily_views: Views per day
        watch_duration: Watch duration per view
        days: Number of days
        pattern: Distribution pattern
        
    Returns:
        Configured ViewScheduler
    """
    scheduler = ViewScheduler()
    
    start = datetime.now()
    
    for day in range(days):
        day_start = start + timedelta(days=day)
        
        # Variance in daily views
        day_views = daily_views + random.randint(-daily_views // 5, daily_views // 5)
        
        scheduler.schedule_campaign(
            video_url=video_url,
            watch_duration=watch_duration,
            num_views=day_views,
            duration_hours=24,
            pattern=pattern,
            start_time=day_start
        )
    
    logger.info(f"Created {days}-day schedule with ~{daily_views} views/day")
    
    return scheduler
