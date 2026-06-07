"""
Main Window View for Atlas Assistant
"""
import customtkinter as ctk
from typing import Callable, Optional
import threading
import queue
from datetime import datetime

from ..styles import COLORS, FONTS
from ..components import (
    AnimatedButton, IconButton, GlassCard, MessageBubble,
    VoiceButton, QuickActionButton, SliderControl, StatusIndicator
)


class MainWindow(ctk.CTk):
    """Main application window"""
    
    def __init__(self, assistant=None):
        super().__init__()
        
        self.assistant = assistant
        self.message_queue = queue.Queue()
        self.is_listening = False
        
        self._setup_window()
        self._create_ui()
        self._start_queue_processor()
    
    def _setup_window(self):
        """Configure main window"""
        self.title("Atlas - Desktop Assistant")
        self.geometry("900x650")
        self.minsize(700, 500)
        
        # Set theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Configure colors
        self.configure(fg_color=COLORS['bg_dark'])
        
        # Grid configuration
        self.grid_columnconfigure(0, weight=0)  # Sidebar
        self.grid_columnconfigure(1, weight=1)  # Main content
        self.grid_rowconfigure(0, weight=1)
    
    def _create_ui(self):
        """Create the main UI"""
        self._create_sidebar()
        self._create_main_area()
    
    def _create_sidebar(self):
        """Create sidebar with controls"""
        sidebar = ctk.CTkFrame(
            self,
            width=280,
            fg_color=COLORS['bg_darker'],
            corner_radius=0
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        
        # Header
        header = ctk.CTkFrame(sidebar, fg_color='transparent')
        header.pack(fill='x', padx=20, pady=20)
        
        ctk.CTkLabel(
            header,
            text="🤖 Atlas",
            font=(FONTS['family'], FONTS['title_size'], 'bold'),
            text_color=COLORS['primary']
        ).pack(anchor='w')
        
        ctk.CTkLabel(
            header,
            text="Desktop Assistant",
            font=(FONTS['family'], FONTS['small_size']),
            text_color=COLORS['text_secondary']
        ).pack(anchor='w')
        
        # Status
        status_frame = ctk.CTkFrame(sidebar, fg_color='transparent')
        status_frame.pack(fill='x', padx=20, pady=10)
        
        self.status_indicator = StatusIndicator(status_frame)
        self.status_indicator.pack(side='left')
        
        self.status_label = ctk.CTkLabel(
            status_frame,
            text="Ready",
            font=(FONTS['family'], FONTS['small_size']),
            text_color=COLORS['text_secondary']
        )
        self.status_label.pack(side='left', padx=10)
        
        # Divider
        ctk.CTkFrame(sidebar, height=1, fg_color=COLORS['border']).pack(
            fill='x', padx=20, pady=15
        )
        
        # Quick Controls Label
        ctk.CTkLabel(
            sidebar,
            text="QUICK CONTROLS",
            font=(FONTS['family'], FONTS['small_size'], 'bold'),
            text_color=COLORS['text_muted']
        ).pack(anchor='w', padx=20, pady=(0, 10))
        
        # Volume Slider
        self.volume_slider = SliderControl(
            sidebar,
            label="Volume",
            icon="🔊",
            command=self._on_volume_change
        )
        self.volume_slider.pack(fill='x', padx=20, pady=5)
        
        # Brightness Slider
        self.brightness_slider = SliderControl(
            sidebar,
            label="Brightness",
            icon="☀️",
            command=self._on_brightness_change
        )
        self.brightness_slider.pack(fill='x', padx=20, pady=5)
        
        # Divider
        ctk.CTkFrame(sidebar, height=1, fg_color=COLORS['border']).pack(
            fill='x', padx=20, pady=15
        )
        
        # Quick Actions Label
        ctk.CTkLabel(
            sidebar,
            text="QUICK ACTIONS",
            font=(FONTS['family'], FONTS['small_size'], 'bold'),
            text_color=COLORS['text_muted']
        ).pack(anchor='w', padx=20, pady=(0, 10))
        
        # Quick action buttons
        actions_frame = ctk.CTkFrame(sidebar, fg_color='transparent')
        actions_frame.pack(fill='x', padx=20)
        
        quick_actions = [
            ("🖥️", "Desktop", lambda: self._execute("show desktop")),
            ("📸", "Screenshot", lambda: self._execute("screenshot")),
            ("🔒", "Lock", lambda: self._execute("lock screen")),
            ("📰", "News", lambda: self._execute("tell me the news")),
        ]
        
        for i, (icon, text, cmd) in enumerate(quick_actions):
            row = i // 2
            col = i % 2
            btn = QuickActionButton(actions_frame, text=text, icon=icon, command=cmd)
            btn.grid(row=row, column=col, padx=3, pady=3, sticky='ew')
        
        actions_frame.grid_columnconfigure(0, weight=1)
        actions_frame.grid_columnconfigure(1, weight=1)
        
        # Divider
        ctk.CTkFrame(sidebar, height=1, fg_color=COLORS['border']).pack(
            fill='x', padx=20, pady=15
        )
        
        # Language Selector
        ctk.CTkLabel(
            sidebar,
            text="LANGUAGE",
            font=(FONTS['family'], FONTS['small_size'], 'bold'),
            text_color=COLORS['text_muted']
        ).pack(anchor='w', padx=20, pady=(0, 5))
        
        self.language_var = ctk.StringVar(value="English")
        self.language_dropdown = ctk.CTkOptionMenu(
            sidebar,
            values=["English", "Hindi", "Spanish", "French", "German"],
            variable=self.language_var,
            command=self._on_language_change,
            fg_color=COLORS['bg_card'],
            button_color=COLORS['primary'],
            button_hover_color=COLORS['primary_hover'],
            dropdown_fg_color=COLORS['bg_card'],
            dropdown_hover_color=COLORS['bg_hover'],
            font=(FONTS['family'], FONTS['small_size']),
            width=140
        )
        self.language_dropdown.pack(anchor='w', padx=20, pady=(0, 10))
        
        # System Info at bottom
        sys_frame = ctk.CTkFrame(sidebar, fg_color='transparent')
        sys_frame.pack(side='bottom', fill='x', padx=20, pady=20)
        
        self.sys_info_label = ctk.CTkLabel(
            sys_frame,
            text="CPU: --% | RAM: --%",
            font=(FONTS['family'], FONTS['small_size']),
            text_color=COLORS['text_muted']
        )
        self.sys_info_label.pack()
        
        # Update system info periodically
        self._update_system_info()
    
    def _create_main_area(self):
        """Create main chat area"""
        main = ctk.CTkFrame(self, fg_color=COLORS['bg_dark'], corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=0)
        
        # Chat area
        chat_container = ctk.CTkFrame(main, fg_color='transparent')
        chat_container.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        chat_container.grid_columnconfigure(0, weight=1)
        chat_container.grid_rowconfigure(0, weight=1)
        
        # Scrollable frame for messages
        self.chat_frame = ctk.CTkScrollableFrame(
            chat_container,
            fg_color='transparent',
            scrollbar_button_color=COLORS['bg_card'],
            scrollbar_button_hover_color=COLORS['bg_hover']
        )
        self.chat_frame.grid(row=0, column=0, sticky="nsew")
        self.chat_frame.grid_columnconfigure(0, weight=1)
        
        self.messages = []
        self.message_row = 0
        
        # Input area
        input_container = ctk.CTkFrame(main, fg_color=COLORS['bg_darker'], height=100)
        input_container.grid(row=1, column=0, sticky="ew")
        input_container.grid_propagate(False)
        
        input_inner = ctk.CTkFrame(input_container, fg_color='transparent')
        input_inner.pack(fill='both', expand=True, padx=20, pady=15)
        
        # Text input row
        input_row = ctk.CTkFrame(input_inner, fg_color='transparent')
        input_row.pack(fill='x')
        
        self.input_entry = ctk.CTkEntry(
            input_row,
            placeholder_text="Type a command or question...",
            height=45,
            font=(FONTS['family'], FONTS['body_size']),
            fg_color=COLORS['bg_card'],
            border_color=COLORS['border'],
            text_color=COLORS['text'],
            corner_radius=12
        )
        self.input_entry.pack(side='left', fill='x', expand=True, padx=(0, 10))
        self.input_entry.bind('<Return>', self._on_text_submit)
        
        # Voice button
        self.voice_btn = VoiceButton(input_row, command=self._on_voice_click)
        self.voice_btn.pack(side='right')
        
        # Send button
        self.send_btn = AnimatedButton(
            input_row,
            text="Send",
            width=80,
            command=self._on_text_submit
        )
        self.send_btn.pack(side='right', padx=(0, 10))
    
    def add_message(self, text: str, is_user: bool = False):
        """Add a message to the chat"""
        # Container for alignment
        container = ctk.CTkFrame(self.chat_frame, fg_color='transparent')
        container.grid(row=self.message_row, column=0, sticky='ew', pady=5)
        container.grid_columnconfigure(0, weight=1)
        
        # Message bubble
        bubble = MessageBubble(container, text, is_user)
        
        if is_user:
            bubble.grid(row=0, column=0, sticky='e', padx=(100, 0))
        else:
            bubble.grid(row=0, column=0, sticky='w', padx=(0, 100))
        
        self.messages.append(bubble)
        self.message_row += 1
        
        # Scroll to bottom
        self.chat_frame._parent_canvas.yview_moveto(1.0)
    
    def set_status(self, status: str, text: str = ""):
        """Set status indicator"""
        self.status_indicator.set_status(status)
        if text:
            self.status_label.configure(text=text)
    
    def _on_text_submit(self, event=None):
        """Handle text submission"""
        text = self.input_entry.get().strip()
        if text:
            self.input_entry.delete(0, 'end')
            self.add_message(text, is_user=True)
            self._execute(text)
    
    def _on_voice_click(self):
        """Handle voice button click"""
        if self.is_listening:
            self._stop_listening()
        else:
            self._start_listening()
    
    def _start_listening(self):
        """Start voice recognition"""
        self.is_listening = True
        self.voice_btn.set_active(True)
        self.set_status("listening", "Listening...")
        
        def listen():
            if self.assistant and self.assistant.is_ready:
                text = self.assistant.listen()
                self.message_queue.put(('listened', text))
            else:
                self.message_queue.put(('listened', ''))
        
        threading.Thread(target=listen, daemon=True).start()
    
    def _stop_listening(self):
        """Stop voice recognition"""
        self.is_listening = False
        self.voice_btn.set_active(False)
        self.set_status("idle", "Ready")
    
    def _execute(self, command: str):
        """Execute a command"""
        self.set_status("thinking", "Processing...")
        
        def process():
            if self.assistant and self.assistant.is_ready:
                response = self.assistant.execute(command)
                self.message_queue.put(('response', response))
            else:
                self.message_queue.put(('response', "Assistant not ready"))
        
        threading.Thread(target=process, daemon=True).start()
    
    def _on_volume_change(self, value: int):
        """Handle volume slider change"""
        if self.assistant and self.assistant.is_ready:
            self.assistant.system.volume.set_volume(value)
    
    def _on_brightness_change(self, value: int):
        """Handle brightness slider change"""
        if self.assistant and self.assistant.is_ready:
            self.assistant.system.brightness.set_brightness(value)
    
    def _on_language_change(self, selection: str):
        """Handle language dropdown change"""
        lang_map = {
            'English': 'en',
            'Hindi': 'hi',
            'Spanish': 'es',
            'French': 'fr',
            'German': 'de'
        }
        
        lang_code = lang_map.get(selection, 'en')
        
        if self.assistant and self.assistant.is_ready:
            changed = False
            if hasattr(self.assistant, 'set_language'):
                changed = self.assistant.set_language(lang_code)
            elif self.assistant.language:
                changed = self.assistant.language.set_language(lang_code)
                if changed and self.assistant.memory:
                    self.assistant.memory.set_setting('language', lang_code)

            if changed and self.assistant.language:
                greeting = self.assistant.language.get_greeting()
                self.add_message(f"Language changed to {selection}. {greeting}!", is_user=False)
    
    def _update_system_info(self):
        """Update system info display"""
        if self.assistant and self.assistant.is_ready:
            try:
                cpu = self.assistant.system.system.get_cpu_usage()
                mem = self.assistant.system.system.get_memory()
                mem_pct = mem.get('percent', 0) if mem else 0
                self.sys_info_label.configure(text=f"CPU: {cpu:.0f}% | RAM: {mem_pct:.0f}%")
                
                # Update sliders
                vol = self.assistant.system.volume.get_volume()
                if vol >= 0:
                    self.volume_slider.set_value(vol)
                
                bright = self.assistant.system.brightness.get_brightness()
                if bright >= 0:
                    self.brightness_slider.set_value(bright)
            except:
                pass
        
        self.after(5000, self._update_system_info)
    
    def _start_queue_processor(self):
        """Start processing message queue"""
        self._process_queue()
    
    def _process_queue(self):
        """Process queued messages"""
        try:
            while True:
                msg = self.message_queue.get_nowait()
                action, data = msg
                
                if action == 'listened':
                    self._stop_listening()
                    if data:
                        self.add_message(data, is_user=True)
                        self._execute(data)
                
                elif action == 'response':
                    self.set_status("idle", "Ready")
                    if data:
                        self.add_message(data, is_user=False)
                
                elif action == 'status':
                    self.set_status(data[0], data[1])
                
        except queue.Empty:
            pass
        
        self.after(100, self._process_queue)
    
    def on_assistant_ready(self):
        """Called when assistant is ready"""
        self.set_status("idle", "Ready")
        
        # Greet user
        if self.assistant:
            greeting = self.assistant.greet()
            self.add_message(greeting, is_user=False)
