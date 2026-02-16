
import customtkinter as ctk
import threading
import time
from typing import Dict, Any
from .theme import AppTheme as Theme
from .components import ModernCard, StatusBadge

class WorkerTile(ctk.CTkFrame):
    """A tile representing an active browser worker."""
    
    def __init__(self, master, worker_id: str, **kwargs):
        super().__init__(
            master, 
            fg_color=Theme.BG_CARD, 
            border_color=Theme.BORDER_DEFAULT,
            border_width=1,
            corner_radius=Theme.RADIUS_MD,
            **kwargs
        )
        
        self.worker_id = worker_id
        
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 5))
        
        self.title_label = ctk.CTkLabel(
            header, 
            text=f"Worker {worker_id}", 
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold")
        )
        self.title_label.pack(side="left")
        
        self.status_badge = StatusBadge(header, "Idle", "neutral")
        self.status_badge.pack(side="right")
        
        # Stats
        self.stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.stats_frame.pack(fill="x", padx=10, pady=5)
        
        self.url_label = ctk.CTkLabel(
            self.stats_frame, 
            text="URL: -",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XS),
            text_color=Theme.TEXT_MUTED,
            wraplength=180
        )
        self.url_label.pack(anchor="w")
        
        self.proxy_label = ctk.CTkLabel(
            self.stats_frame, 
            text="Proxy: -",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XS),
            text_color=Theme.TEXT_MUTED
        )
        self.proxy_label.pack(anchor="w")
        
        self.progress = ctk.CTkProgressBar(
            self, 
            height=4, 
            progress_color=Theme.PRIMARY,
            fg_color=Theme.BG_ELEVATED
        )
        self.progress.pack(fill="x", padx=10, pady=(5, 10))
        self.progress.set(0)

    def update_info(self, status: str, url: str = None, proxy: str = None, progress: float = None):
        """Update worker information."""
        if status:
            color = "success" if status == "Watching" else "info" if status == "Initializing" else "neutral"
            self.status_badge.update_status(status, color)
        if url:
            self.url_label.configure(text=f"URL: {url[:40]}...")
        if proxy:
            self.proxy_label.configure(text=f"Proxy: {proxy[:30]}")
        if progress is not None:
            self.progress.set(progress)

class WorkersPanel(ctk.CTkScrollableFrame):
    """Grid display for active browser workers."""
    
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.workers: Dict[str, WorkerTile] = {}
        self.column_count = 3
        
        # Grid config
        for i in range(self.column_count):
            self.grid_columnconfigure(i, weight=1)

    def register_worker(self, worker_id: str):
        """Add a new worker tile if it doesn't exist."""
        if worker_id not in self.workers:
            row = len(self.workers) // self.column_count
            col = len(self.workers) % self.column_count
            
            tile = WorkerTile(self, worker_id)
            tile.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            self.workers[worker_id] = tile
            return tile
        return self.workers[worker_id]

    def clear_workers(self):
        """Remove all worker tiles."""
        for tile in self.workers.values():
            tile.destroy()
        self.workers = {}

    def update_worker(self, worker_id: str, **kwargs):
        """Update a specific worker's info."""
        if worker_id in self.workers:
            self.workers[worker_id].update_info(**kwargs)
        else:
            tile = self.register_worker(worker_id)
            tile.update_info(**kwargs)
