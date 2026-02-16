
class LiveProgressPanel(ctk.CTkFrame):
    """Panel for displaying live campaign progress."""
    
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.message_queue = queue.Queue()
        self._build_ui()
        self._poll_messages()
        
    def _build_ui(self):
        # Header
        SectionHeader(
            self,
            title="📊 Live Progress",
            subtitle="Real-time monitoring of view operations"
        ).pack(fill="x", pady=(0, Theme.PAD_MD))
        
        # Progress Card
        self.progress_card = ModernCard(self, show_border=True)
        self.progress_card.pack(fill="both", expand=True)
        
        # Status Label
        self.status_label = ctk.CTkLabel(
            self.progress_card.content,
            text="Waiting for campaign...",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LG, "bold"),
            text_color=Theme.TEXT_SECONDARY
        )
        self.status_label.pack(pady=(0, Theme.PAD_MD), anchor="w")
        
        # Progress bar
        self.progress = ctk.CTkProgressBar(
            self.progress_card.content,
            fg_color=Theme.BG_ELEVATED,
            progress_color=Theme.SUCCESS,
            height=15,
            corner_radius=8
        )
        self.progress.pack(fill="x", pady=Theme.PAD_SM)
        self.progress.set(0)
        
        # Stats Row
        stats_row = ctk.CTkFrame(self.progress_card.content, fg_color="transparent")
        stats_row.pack(fill="x", pady=Theme.PAD_MD)
        
        self.views_label = ctk.CTkLabel(
            stats_row, 
            text="Views: 0/0", 
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold")
        )
        self.views_label.pack(side="left", padx=(0, Theme.PAD_XL))
        
        # Log area
        ctk.CTkLabel(
            self.progress_card.content,
            text="Activity Log",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM, "bold"),
            text_color=Theme.TEXT_SECONDARY
        ).pack(anchor="w", pady=(Theme.PAD_LG, Theme.PAD_XS))
        
        self.log_text = ctk.CTkTextbox(
            self.progress_card.content,
            fg_color=Theme.BG_ELEVATED,
            text_color=Theme.TEXT_SECONDARY,
            font=(Theme.FONT_FAMILY_MONO, Theme.FONT_SIZE_SM),
            corner_radius=Theme.RADIUS_MD,
            height=300
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

    def _log(self, message: str):
        """Add log message."""
        self.log_text.configure(state="normal")
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{timestamp}] {message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def queue_update(self, msg_type: str, data):
        """Thread-safe method to enqueue UI updates."""
        self.message_queue.put((msg_type, data))

    def _poll_messages(self):
        """Poll for messages."""
        try:
            while True:
                try:
                    msg_type, data = self.message_queue.get_nowait()
                    
                    if msg_type == "progress":
                        current, total, message = data
                        self._update_progress_ui(current, total, message)
                    elif msg_type == "log":
                        self._log(data)
                    elif msg_type == "status":
                        self.status_label.configure(text=data)
                    elif msg_type == "reset":
                        self.progress.set(0)
                        self.views_label.configure(text="Views: 0/0")
                        self.log_text.configure(state="normal")
                        self.log_text.delete("1.0", "end")
                        self.log_text.configure(state="disabled")
                        self.status_label.configure(text="Ready")
                        
                except queue.Empty:
                    break
        except Exception:
            pass
        
        self.after(100, self._poll_messages)

    def _update_progress_ui(self, current: int, total: int, message: str = ""):
        """Update progress UI elements."""
        progress_val = current / total if total > 0 else 0
        self.progress.set(progress_val)
        self.views_label.configure(text=f"Views: {current}/{total}")
        
        if message:
            self._log(message)
