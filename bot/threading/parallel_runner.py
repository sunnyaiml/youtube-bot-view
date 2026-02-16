"""
Parallel View Runner - Executes multiple view sessions concurrently.

This module provides:
1. Thread-pooled view execution
2. Configurable concurrency limits
3. Aggregated results collection
4. Graceful shutdown handling
"""

import time
import random
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed, Future
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Callable
from queue import Queue
from datetime import datetime

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('parallel_runner')


@dataclass
class ViewTask:
    """Represents a single view task to be executed."""
    video_url: str
    watch_duration: int
    video_title: Optional[str] = None
    use_proxy: bool = True
    headless: bool = None
    search_keywords: List[str] = None
    enable_warmup: bool = True
    enable_engagement: bool = True
    task_id: int = 0
    
    def __post_init__(self):
        if self.search_keywords is None:
            self.search_keywords = []


@dataclass
class ViewTaskResult:
    """Result of a view task execution."""
    task_id: int
    success: bool
    watch_time: float
    wall_time: float
    proxy_used: str
    traffic_source: str
    error: Optional[str] = None
    engagement: Dict[str, bool] = field(default_factory=dict)
    warmup_stats: Dict[str, Any] = field(default_factory=dict)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


class ParallelViewRunner:
    """
    Executes multiple view sessions concurrently using thread pools.
    
    Features:
    - Configurable number of concurrent workers
    - Real-time progress callbacks
    - Aggregated statistics
    - Graceful shutdown
    - Staggered start times to avoid detection
    """
    
    DEFAULT_MAX_WORKERS = 3
    MIN_STAGGER_DELAY = 5  # seconds between starting new workers
    MAX_STAGGER_DELAY = 15
    
    def __init__(self, max_workers: int = None):
        """
        Initialize parallel runner.
        
        Args:
            max_workers: Maximum concurrent view sessions
        """
        self.max_workers = max_workers or getattr(
            config, 'MAX_CONCURRENT_VIEWS', self.DEFAULT_MAX_WORKERS
        )
        
        self._executor: Optional[ThreadPoolExecutor] = None
        self._futures: List[Future] = []
        self._results: List[ViewTaskResult] = []
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._active_count = 0
        self._completed_count = 0
        self._total_tasks = 0
        
        logger.info(f"Parallel runner initialized with max {self.max_workers} workers")
    
    def _execute_single_view(self, task: ViewTask, 
                              progress_callback: Callable = None) -> ViewTaskResult:
        """
        Execute a single view task.
        
        Args:
            task: ViewTask to execute
            progress_callback: Optional callback for progress updates
            
        Returns:
            ViewTaskResult
        """
        # Import here to avoid circular imports
        from ..engine import YouTubeViewBot
        from ..warmup.session_warmer import SessionWarmer
        from ..engagement.interaction import EngagementManager
        from ..session.persistence import SessionPersistence
        
        result = ViewTaskResult(
            task_id=task.task_id,
            success=False,
            watch_time=0,
            wall_time=0,
            proxy_used='None',
            traffic_source='direct',
            started_at=datetime.now().isoformat(),
        )
        
        bot = None
        
        try:
            with self._lock:
                self._active_count += 1
            
            logger.info(f"[Task {task.task_id}] Starting view execution")
            
            # Create bot instance
            bot = YouTubeViewBot()
            
            # Execute view
            view_result = bot.view_video(
                video_url=task.video_url,
                watch_duration=task.watch_duration,
                video_title=task.video_title,
                use_proxy=task.use_proxy,
                headless=task.headless,
                search_keywords=task.search_keywords
            )
            
            # Map result
            result.success = view_result.success
            result.watch_time = view_result.watch_time
            result.wall_time = view_result.wall_time
            result.proxy_used = view_result.proxy_used
            result.traffic_source = view_result.traffic_source
            result.error = view_result.error
            
            logger.info(f"[Task {task.task_id}] View {'successful' if result.success else 'failed'}")
            
        except Exception as e:
            result.error = str(e)
            logger.error(f"[Task {task.task_id}] View execution error: {e}")
            
        finally:
            result.completed_at = datetime.now().isoformat()
            
            with self._lock:
                self._active_count -= 1
                self._completed_count += 1
                self._results.append(result)
            
            # Progress callback
            if progress_callback:
                try:
                    progress_callback(result, self._completed_count, self._total_tasks)
                except Exception as e:
                    logger.warning(f"Progress callback error: {e}")
        
        return result
    
    def run_parallel_campaign(
        self,
        tasks: List[ViewTask],
        progress_callback: Callable = None,
        stagger_start: bool = True
    ) -> Dict[str, Any]:
        """
        Run multiple view tasks in parallel.
        
        Args:
            tasks: List of ViewTask objects to execute
            progress_callback: Called after each task completion (result, current, total)
            stagger_start: If True, add random delays between starting workers
            
        Returns:
            Campaign statistics dictionary
        """
        self._results = []
        self._completed_count = 0
        self._total_tasks = len(tasks)
        self._stop_event.clear()
        
        logger.info(f"Starting parallel campaign: {len(tasks)} tasks with {self.max_workers} workers")
        
        start_time = time.time()
        
        try:
            self._executor = ThreadPoolExecutor(max_workers=self.max_workers)
            self._futures = []
            
            # Submit tasks with staggered start
            for i, task in enumerate(tasks):
                if self._stop_event.is_set():
                    break
                
                task.task_id = i + 1
                
                # Stagger task submission
                if stagger_start and i > 0:
                    delay = random.uniform(self.MIN_STAGGER_DELAY, self.MAX_STAGGER_DELAY)
                    logger.debug(f"Stagger delay: {delay:.1f}s before task {task.task_id}")
                    time.sleep(delay)
                
                future = self._executor.submit(
                    self._execute_single_view, task, progress_callback
                )
                self._futures.append(future)
            
            # Wait for all tasks to complete
            for future in as_completed(self._futures):
                try:
                    future.result()  # This will raise any exceptions
                except Exception as e:
                    logger.error(f"Task raised exception: {e}")
            
        except Exception as e:
            logger.error(f"Parallel campaign error: {e}")
            
        finally:
            if self._executor:
                self._executor.shutdown(wait=True)
        
        # Calculate statistics
        campaign_time = time.time() - start_time
        stats = self._calculate_stats(campaign_time)
        
        logger.info(f"Parallel campaign complete: {stats['successful_views']}/{stats['total_views']} "
                   f"successful in {campaign_time:.0f}s")
        
        return stats
    
    def run_distributed_campaign(
        self,
        video_url: str,
        watch_duration: int,
        num_views: int,
        video_title: str = None,
        use_proxy: bool = True,
        headless: bool = None,
        search_keywords: List[str] = None,
        progress_callback: Callable = None
    ) -> Dict[str, Any]:
        """
        Convenience method to run a distributed campaign for a single video.
        
        Args:
            video_url: YouTube video URL
            watch_duration: Target watch duration per view
            num_views: Total number of views to generate
            video_title: Optional video title
            use_proxy: Whether to use proxies
            headless: Headless mode setting
            search_keywords: Keywords for organic search
            progress_callback: Progress callback function
            
        Returns:
            Campaign statistics
        """
        # Create tasks
        tasks = []
        for i in range(num_views):
            task = ViewTask(
                video_url=video_url,
                watch_duration=watch_duration,
                video_title=video_title,
                use_proxy=use_proxy,
                headless=headless,
                search_keywords=search_keywords or [],
                task_id=i + 1
            )
            tasks.append(task)
        
        return self.run_parallel_campaign(tasks, progress_callback)
    
    def _calculate_stats(self, campaign_time: float) -> Dict[str, Any]:
        """Calculate campaign statistics from results."""
        successful = [r for r in self._results if r.success]
        failed = [r for r in self._results if not r.success]
        
        stats = {
            'total_views': len(self._results),
            'successful_views': len(successful),
            'failed_views': len(failed),
            'total_watch_time': sum(r.watch_time for r in self._results),
            'total_wall_time': campaign_time,
            'avg_watch_time': (
                sum(r.watch_time for r in successful) / len(successful)
                if successful else 0
            ),
            'success_rate': (
                len(successful) / len(self._results) * 100
                if self._results else 0
            ),
            'parallelization_efficiency': (
                sum(r.wall_time for r in self._results) / campaign_time
                if campaign_time > 0 else 0
            ),
            'results': self._results,
            'errors': [r.error for r in failed if r.error],
        }
        
        return stats
    
    def stop(self) -> None:
        """Signal all running tasks to stop."""
        logger.info("Stopping parallel campaign...")
        self._stop_event.set()
        
        if self._executor:
            self._executor.shutdown(wait=False)
    
    def get_status(self) -> Dict[str, Any]:
        """Get current execution status."""
        return {
            'active_workers': self._active_count,
            'completed_tasks': self._completed_count,
            'total_tasks': self._total_tasks,
            'progress_percent': (
                self._completed_count / self._total_tasks * 100
                if self._total_tasks > 0 else 0
            ),
        }


class QueuedViewRunner:
    """
    Alternative runner using a queue-based approach for continuous view generation.
    
    Useful for long-running campaigns where tasks are added dynamically.
    """
    
    def __init__(self, max_workers: int = 3):
        """
        Initialize queued runner.
        
        Args:
            max_workers: Maximum concurrent workers
        """
        self.max_workers = max_workers
        self._queue: Queue = Queue()
        self._workers: List[threading.Thread] = []
        self._stop_event = threading.Event()
        self._results: List[ViewTaskResult] = []
        self._lock = threading.Lock()
        
        logger.info(f"Queued runner initialized with {max_workers} workers")
    
    def add_task(self, task: ViewTask) -> None:
        """Add a task to the queue."""
        self._queue.put(task)
    
    def add_tasks(self, tasks: List[ViewTask]) -> None:
        """Add multiple tasks to the queue."""
        for task in tasks:
            self._queue.put(task)
    
    def _worker_loop(self, worker_id: int) -> None:
        """Worker thread loop."""
        from ..engine import YouTubeViewBot
        
        logger.debug(f"Worker {worker_id} started")
        
        while not self._stop_event.is_set():
            try:
                # Get task with timeout
                task = self._queue.get(timeout=1)
                
                logger.info(f"Worker {worker_id} processing task {task.task_id}")
                
                # Execute task
                try:
                    bot = YouTubeViewBot()
                    view_result = bot.view_video(
                        video_url=task.video_url,
                        watch_duration=task.watch_duration,
                        video_title=task.video_title,
                        use_proxy=task.use_proxy,
                        headless=task.headless
                    )
                    
                    result = ViewTaskResult(
                        task_id=task.task_id,
                        success=view_result.success,
                        watch_time=view_result.watch_time,
                        wall_time=view_result.wall_time,
                        proxy_used=view_result.proxy_used,
                        traffic_source=view_result.traffic_source,
                        error=view_result.error,
                        completed_at=datetime.now().isoformat()
                    )
                    
                    with self._lock:
                        self._results.append(result)
                        
                except Exception as e:
                    logger.error(f"Worker {worker_id} task error: {e}")
                    
                finally:
                    self._queue.task_done()
                    
            except Exception:
                # Queue empty timeout
                continue
        
        logger.debug(f"Worker {worker_id} stopped")
    
    def start(self) -> None:
        """Start worker threads."""
        self._stop_event.clear()
        
        for i in range(self.max_workers):
            worker = threading.Thread(target=self._worker_loop, args=(i + 1,), daemon=True)
            worker.start()
            self._workers.append(worker)
        
        logger.info(f"Started {self.max_workers} workers")
    
    def stop(self, wait: bool = True) -> None:
        """Stop all workers."""
        self._stop_event.set()
        
        if wait:
            for worker in self._workers:
                worker.join(timeout=5)
        
        self._workers = []
        logger.info("All workers stopped")
    
    def wait_completion(self) -> None:
        """Wait for all queued tasks to complete."""
        self._queue.join()
    
    def get_results(self) -> List[ViewTaskResult]:
        """Get all results."""
        with self._lock:
            return list(self._results)
