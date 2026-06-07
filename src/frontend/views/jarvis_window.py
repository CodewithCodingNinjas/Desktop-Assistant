"""
JARVIS-Style Futuristic Main Window
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import Canvas
import math
import threading
import queue
from datetime import datetime
from typing import Optional
import time

from ..styles import COLORS, FONTS
from ...backend.core.config import ASSISTANT_NAME, WAKE_WORD


class JarvisWindow(ctk.CTk):
    """JARVIS-style futuristic interface"""
    
    # Futuristic color scheme
    JARVIS_COLORS = {
        'bg': '#0a0a12',
        'bg_dark': '#050508',
        'cyan': '#00d4ff',
        'cyan_dim': '#006680',
        'cyan_glow': '#00ffff',
        'orange': '#ff6600',
        'orange_dim': '#803300',
        'blue': '#0066ff',
        'purple': '#9933ff',
        'text': '#ffffff',
        'text_dim': '#80c4d4',
        'ring_outer': '#00d4ff',
        'ring_inner': '#ff6600',
    }
    
    def __init__(self, assistant=None):
        super().__init__()
        
        self.assistant = assistant
        self.message_queue = queue.Queue()
        self.is_listening = False
        self.continuous_listening = True  # Always listening mode
        self.animation_running = True
        self.angle = 0
        self.pulse = 0
        self.response_text = "Initializing..."
        self.status_text = "STANDBY"
        
        self._setup_window()
        self._create_ui()
        self._start_animations()
        self._start_queue_processor()
    
    def _setup_window(self):
        """Setup fullscreen window"""
        self.title("Atlas - AI Assistant")
        
        # Get screen dimensions
        self.screen_width = self.winfo_screenwidth()
        self.screen_height = self.winfo_screenheight()
        
        # Fullscreen
        self.attributes('-fullscreen', True)
        self.configure(fg_color=self.JARVIS_COLORS['bg'])
        
        # Bind escape to exit fullscreen
        self.bind('<Escape>', self._toggle_fullscreen)
        self.bind('<F11>', self._toggle_fullscreen)
        
        # Hide cursor after inactivity
        self.bind('<Motion>', self._show_cursor)
        
        # Click anywhere to start listening
        self.bind('<Button-1>', self._on_click)
        
        # Keyboard input
        self.bind('<Key>', self._on_key)
    
    def _toggle_fullscreen(self, event=None):
        """Toggle fullscreen mode"""
        is_fullscreen = self.attributes('-fullscreen')
        self.attributes('-fullscreen', not is_fullscreen)
        if not is_fullscreen:
            self.geometry(f"{self.screen_width}x{self.screen_height}")
    
    def _show_cursor(self, event=None):
        """Show cursor on mouse movement"""
        self.config(cursor="arrow")
    
    def _create_ui(self):
        """Create the JARVIS-style UI"""
        # Main canvas for HUD elements
        self.canvas = Canvas(
            self,
            width=self.screen_width,
            height=self.screen_height,
            bg=self.JARVIS_COLORS['bg'],
            highlightthickness=0
        )
        self.canvas.pack(fill='both', expand=True)
        
        # Center coordinates
        self.cx = self.screen_width // 2
        self.cy = self.screen_height // 2 - 50
        
        # Draw static background elements
        self._draw_background()
        
        # Create text elements
        self._create_text_elements()
        
        # Create control buttons (semi-transparent at bottom)
        self._create_controls()
    
    def _draw_background(self):
        """Draw the futuristic background"""
        # Dark radial gradient effect (simulated with circles)
        for i in range(20, 0, -1):
            radius = i * 50
            color_val = int(10 + i * 0.5)
            color = f'#{color_val:02x}{color_val:02x}{int(color_val*1.2):02x}'
            self.canvas.create_oval(
                self.cx - radius, self.cy - radius,
                self.cx + radius, self.cy + radius,
                fill=color, outline=''
            )
        
        # Draw corner decorations
        self._draw_corner_elements()
        
        # Draw side panels
        self._draw_side_panels()
    
    def _draw_corner_elements(self):
        """Draw HUD corner elements"""
        # Top left corner
        self.canvas.create_line(20, 60, 20, 20, 60, 20, 
                               fill=self.JARVIS_COLORS['cyan_dim'], width=2)
        self.canvas.create_line(25, 65, 25, 25, 65, 25,
                               fill=self.JARVIS_COLORS['cyan'], width=1)
        
        # Top right corner
        self.canvas.create_line(self.screen_width-20, 60, self.screen_width-20, 20, 
                               self.screen_width-60, 20,
                               fill=self.JARVIS_COLORS['cyan_dim'], width=2)
        
        # Bottom left corner
        self.canvas.create_line(20, self.screen_height-60, 20, self.screen_height-20,
                               60, self.screen_height-20,
                               fill=self.JARVIS_COLORS['cyan_dim'], width=2)
        
        # Bottom right corner  
        self.canvas.create_line(self.screen_width-20, self.screen_height-60,
                               self.screen_width-20, self.screen_height-20,
                               self.screen_width-60, self.screen_height-20,
                               fill=self.JARVIS_COLORS['cyan_dim'], width=2)
    
    def _draw_side_panels(self):
        """Draw side panel decorations"""
        panel_y = self.cy - 150
        panel_height = 300
        
        # Left panel
        for i in range(8):
            y = panel_y + i * 40
            width = 80 + (4 - abs(4 - i)) * 20
            alpha = 0.3 + (4 - abs(4 - i)) * 0.1
            self.canvas.create_line(
                30, y, 30 + width, y,
                fill=self.JARVIS_COLORS['cyan_dim'], width=2
            )
            # Small dots
            self.canvas.create_oval(
                25, y-3, 31, y+3,
                fill=self.JARVIS_COLORS['cyan'], outline=''
            )
        
        # Right panel
        for i in range(8):
            y = panel_y + i * 40
            width = 80 + (4 - abs(4 - i)) * 20
            self.canvas.create_line(
                self.screen_width - 30, y, 
                self.screen_width - 30 - width, y,
                fill=self.JARVIS_COLORS['cyan_dim'], width=2
            )
            self.canvas.create_oval(
                self.screen_width - 31, y-3,
                self.screen_width - 25, y+3,
                fill=self.JARVIS_COLORS['cyan'], outline=''
            )
    
    def _create_text_elements(self):
        """Create text display elements"""
        # Title at top
        self.canvas.create_text(
            self.cx, 40,
            text="A T L A S",
            font=('Consolas', 24, 'bold'),
            fill=self.JARVIS_COLORS['cyan'],
            tags='title'
        )
        self.canvas.create_text(
            self.cx, 65,
            text="AI DESKTOP ASSISTANT",
            font=('Consolas', 10),
            fill=self.JARVIS_COLORS['text_dim'],
            tags='subtitle'
        )
        
        # Status indicator (moved higher, above the rings)
        self.status_display = self.canvas.create_text(
            self.cx, self.cy - 220,
            text="● STANDBY",
            font=('Consolas', 14, 'bold'),
            fill=self.JARVIS_COLORS['cyan'],
            tags='status'
        )
        
        # Main response text (center, below rings)
        self.response_display = self.canvas.create_text(
            self.cx, self.cy + 240,
            text="Click anywhere or press SPACE to speak",
            font=('Segoe UI', 16),
            fill=self.JARVIS_COLORS['text'],
            width=680,
            justify='center',
            tags='response'
        )
        
        # Date display (moved lower)
        self.date_display = self.canvas.create_text(
            self.cx, self.cy + 310,
            text=datetime.now().strftime("%d %B, %A"),
            font=('Consolas', 12),
            fill=self.JARVIS_COLORS['text_dim'],
            tags='date'
        )
        
        # Time display (large, at bottom)
        self.time_display = self.canvas.create_text(
            self.cx, self.cy + 360,
            text="",
            font=('Consolas', 42, 'bold'),
            fill=self.JARVIS_COLORS['cyan'],
            tags='time'
        )
        
        # System stats (bottom corners)
        self.cpu_display = self.canvas.create_text(
            100, self.screen_height - 40,
            text="CPU: --%",
            font=('Consolas', 11),
            fill=self.JARVIS_COLORS['text_dim'],
            tags='cpu'
        )
        
        self.ram_display = self.canvas.create_text(
            self.screen_width - 100, self.screen_height - 40,
            text="RAM: --%",
            font=('Consolas', 11),
            fill=self.JARVIS_COLORS['text_dim'],
            tags='ram'
        )
        
        # Instructions
        self.instructions_display = self.canvas.create_text(
            self.cx, self.screen_height - 40,
            text=f"Say '{ASSISTANT_NAME}' + command  |  C: Toggle Mode  |  ESC: Exit",
            font=('Consolas', 10),
            fill=self.JARVIS_COLORS['text_dim'],
            tags='instructions'
        )
    
    def _create_controls(self):
        """Create control buttons"""
        # Create a frame for controls at bottom
        control_frame = ctk.CTkFrame(
            self,
            fg_color='transparent',
            corner_radius=0
        )
        control_frame.place(relx=0.5, rely=0.95, anchor='center')
        
        # Hidden text entry for typing commands
        self.command_entry = ctk.CTkEntry(
            control_frame,
            width=400,
            height=35,
            font=('Consolas', 12),
            fg_color='#1a1a2e',
            border_color=self.JARVIS_COLORS['cyan_dim'],
            text_color=self.JARVIS_COLORS['text'],
            placeholder_text="Type a command...",
            corner_radius=5
        )
        self.command_entry.pack(pady=5)
        self.command_entry.bind('<Return>', self._on_command_enter)
        
        # Initially hide the entry
        control_frame.place_forget()
        self.control_frame = control_frame
        self.controls_visible = False
    
    def _start_animations(self):
        """Start the HUD animations"""
        self._animate_rings()
        self._update_time()
        self._update_system_stats()
    
    def _animate_rings(self):
        """Animate the circular HUD elements"""
        if not self.animation_running:
            return
        
        # Clear previous rings
        self.canvas.delete('ring')
        self.canvas.delete('arc')
        self.canvas.delete('dot')
        
        # Update angles
        self.angle = (self.angle + 1) % 360
        self.pulse = (self.pulse + 0.05) % (2 * math.pi)
        
        # Pulse effect
        pulse_scale = 1 + 0.02 * math.sin(self.pulse)
        
        # Draw outer ring (rotating)
        r1 = int(180 * pulse_scale)
        self._draw_arc_ring(self.cx, self.cy, r1, self.angle, 
                          self.JARVIS_COLORS['cyan'], 'ring')
        
        # Draw middle ring (counter-rotating)
        r2 = int(150 * pulse_scale)
        self._draw_arc_ring(self.cx, self.cy, r2, -self.angle * 1.5,
                          self.JARVIS_COLORS['cyan_dim'], 'ring')
        
        # Draw inner ring
        r3 = int(120 * pulse_scale)
        self._draw_dashed_circle(self.cx, self.cy, r3,
                                self.JARVIS_COLORS['orange'], 'ring')
        
        # Draw innermost solid ring
        r4 = int(100 * pulse_scale)
        self.canvas.create_oval(
            self.cx - r4, self.cy - r4,
            self.cx + r4, self.cy + r4,
            outline=self.JARVIS_COLORS['cyan'],
            width=2, tags='ring'
        )
        
        # Center glow effect
        glow_r = int(80 * pulse_scale)
        for i in range(5):
            gr = glow_r - i * 10
            alpha = int(30 - i * 5)
            glow_color = f'#00{alpha + 40:02x}{alpha + 60:02x}'
            self.canvas.create_oval(
                self.cx - gr, self.cy - gr,
                self.cx + gr, self.cy + gr,
                fill=glow_color, outline='', tags='ring'
            )
        
        # Draw rotating dots on outer ring
        for i in range(12):
            angle_rad = math.radians(self.angle + i * 30)
            x = self.cx + r1 * math.cos(angle_rad)
            y = self.cy + r1 * math.sin(angle_rad)
            size = 4 if i % 3 == 0 else 2
            self.canvas.create_oval(
                x - size, y - size, x + size, y + size,
                fill=self.JARVIS_COLORS['cyan_glow'], outline='', tags='dot'
            )
        
        # Center icon/text
        self.canvas.create_text(
            self.cx, self.cy,
            text="◉" if self.is_listening else "◎",
            font=('Segoe UI Symbol', 60),
            fill=self.JARVIS_COLORS['cyan_glow'] if self.is_listening 
                 else self.JARVIS_COLORS['cyan'],
            tags='ring'
        )
        
        # Update status color based on state
        status_color = self.JARVIS_COLORS['orange'] if self.is_listening \
                      else self.JARVIS_COLORS['cyan']
        self.canvas.itemconfig(self.status_display, fill=status_color)
        
        # Ensure text elements stay on top of animated elements
        self.canvas.tag_raise('response')
        self.canvas.tag_raise('status')
        self.canvas.tag_raise('date')
        self.canvas.tag_raise('time')
        
        # Schedule next frame
        self.after(30, self._animate_rings)
    
    def _draw_arc_ring(self, cx, cy, radius, angle, color, tag):
        """Draw a ring with arc segments"""
        segments = 8
        segment_angle = 360 / segments
        gap = 10
        
        for i in range(segments):
            start = angle + i * segment_angle + gap / 2
            extent = segment_angle - gap
            
            self.canvas.create_arc(
                cx - radius, cy - radius,
                cx + radius, cy + radius,
                start=start, extent=extent,
                style='arc', outline=color, width=3, tags=tag
            )
    
    def _draw_dashed_circle(self, cx, cy, radius, color, tag):
        """Draw a dashed circle"""
        segments = 36
        for i in range(0, segments, 2):
            angle1 = math.radians(i * 10 + self.angle * 0.5)
            angle2 = math.radians((i + 1) * 10 + self.angle * 0.5)
            
            x1 = cx + radius * math.cos(angle1)
            y1 = cy + radius * math.sin(angle1)
            x2 = cx + radius * math.cos(angle2)
            y2 = cy + radius * math.sin(angle2)
            
            self.canvas.create_line(
                x1, y1, x2, y2,
                fill=color, width=2, tags=tag
            )
    
    def _update_time(self):
        """Update time display"""
        now = datetime.now()
        time_str = now.strftime("| %I:%M %p |")
        date_str = now.strftime("%d %B, %A")
        
        self.canvas.itemconfig(self.time_display, text=time_str)
        self.canvas.itemconfig(self.date_display, text=date_str)
        
        self.after(1000, self._update_time)
    
    def _update_system_stats(self):
        """Update system stats display"""
        if self.assistant and self.assistant.is_ready:
            try:
                cpu = self.assistant.system.system.get_cpu_usage()
                mem = self.assistant.system.system.get_memory()
                mem_pct = mem.get('percent', 0) if mem else 0
                
                self.canvas.itemconfig(self.cpu_display, text=f"CPU: {cpu:.0f}%")
                self.canvas.itemconfig(self.ram_display, text=f"RAM: {mem_pct:.0f}%")
            except:
                pass
        
        self.after(2000, self._update_system_stats)
    
    def _on_click(self, event):
        """Handle click - start listening"""
        # Ignore if clicking on entry
        if self.controls_visible:
            return
        
        if not self.is_listening:
            self._start_listening()
    
    def _on_key(self, event):
        """Handle key press"""
        if event.keysym == 'space' and not self.controls_visible:
            if not self.is_listening:
                self._start_listening()
        elif event.keysym.lower() == 'c' and not self.controls_visible:
            self._toggle_continuous_listening()
        elif event.keysym == 'Return' and not self.controls_visible:
            self._toggle_controls()
        elif event.char and event.char.isprintable() and not self.controls_visible:
            if event.char.lower() != 'c':  # Don't open entry for 'c' key
                self._toggle_controls()
                self.command_entry.insert(0, event.char)
                self.command_entry.focus_set()
    
    def _toggle_continuous_listening(self):
        """Toggle continuous listening mode"""
        self.continuous_listening = not self.continuous_listening
        mode = "ON" if self.continuous_listening else "OFF"
        self.set_response(f"Continuous listening: {mode}")
        
        # Update instructions
        if self.continuous_listening:
            self.canvas.itemconfig(self.instructions_display, 
                text=f"Say '{ASSISTANT_NAME}' + command  |  C: Mode (ON)  |  ESC: Exit")
            # Start listening if not already
            if not self.is_listening:
                self.after(1500, self._start_listening)
        else:
            self.canvas.itemconfig(self.instructions_display,
                text=f"C: Mode (OFF)  |  SPACE: Listen  |  Type to command")
    
    def _show_controls_for_input(self):
        """Force the text-command entry visible (used as a fallback)."""
        if not self.controls_visible:
            self.control_frame.place(relx=0.5, rely=0.92, anchor='center')
            self.controls_visible = True
        self.command_entry.focus_set()

    def _toggle_controls(self):
        """Toggle command entry visibility"""
        if self.controls_visible:
            self.control_frame.place_forget()
            self.controls_visible = False
        else:
            self.control_frame.place(relx=0.5, rely=0.92, anchor='center')
            self.controls_visible = True
            self.command_entry.focus_set()
    
    def _on_command_enter(self, event):
        """Handle command entry"""
        command = self.command_entry.get().strip()
        if command:
            self.command_entry.delete(0, 'end')
            self._toggle_controls()
            self.set_response(f"You: {command}")
            self._execute(command)
    
    def _start_listening(self):
        """Start voice recognition"""
        if self.is_listening:
            return  # Already listening, don't start again
        
        self.is_listening = True
        self.set_status("LISTENING")
        self.set_response("Listening...")
        
        def listen():
            if self.assistant and self.assistant.is_ready:
                text = self.assistant.listen()
                self.message_queue.put(('listened', text))
            else:
                self.message_queue.put(('listened', ''))
        
        threading.Thread(target=listen, daemon=True).start()
    
    def _stop_listening(self):
        """Stop listening"""
        self.is_listening = False
        self.set_status("PROCESSING")
    
    def _execute(self, command: str):
        """Execute a command"""
        if not command or not command.strip():
            return
        
        self.set_status("PROCESSING")
        
        def process():
            if self.assistant and self.assistant.is_ready:
                response = self.assistant.execute(command)
                self.message_queue.put(('response', response))
            else:
                self.message_queue.put(('response', "Assistant not ready"))
        
        threading.Thread(target=process, daemon=True).start()
    
    def set_response(self, text: str):
        """Update response display"""
        self.response_text = text
        self.canvas.itemconfig(self.response_display, text=text)
    
    def set_status(self, status: str):
        """Update status display"""
        self.status_text = status
        symbol = "●" if status == "LISTENING" else "◆" if status == "PROCESSING" else "●"
        self.canvas.itemconfig(self.status_display, text=f"{symbol} {status}")
    
    def _start_queue_processor(self):
        """Start processing message queue"""
        self._process_queue()
    
    def _extract_command_after_wake_word(self, text: str) -> str:
        """Extract command after wake word (Atlas)"""
        text_lower = text.lower()
        
        # Check for various wake word patterns
        wake_patterns = [
            WAKE_WORD.lower(),           # "hey atlas"
            ASSISTANT_NAME.lower() + ",", # "atlas,"
            ASSISTANT_NAME.lower() + " ", # "atlas "
        ]
        
        for pattern in wake_patterns:
            if pattern in text_lower:
                # Find position after wake word
                idx = text_lower.find(pattern)
                command = text[idx + len(pattern):].strip()
                # Remove leading comma or space if any
                command = command.lstrip(", ")
                return command
        
        # Check if text starts with assistant name
        if text_lower.startswith(ASSISTANT_NAME.lower()):
            command = text[len(ASSISTANT_NAME):].strip()
            command = command.lstrip(", ")
            return command
        
        return None  # No wake word found
    
    def _process_queue(self):
        """Process queued messages"""
        try:
            while True:
                msg = self.message_queue.get_nowait()
                action, data = msg
                
                if action == 'listened':
                    self._stop_listening()
                    # Recognition engine itself is broken (e.g. missing FLAC
                    # encoder). Tell the user plainly and stop the silent loop.
                    if self.assistant and self.assistant.is_recognition_unavailable(data):
                        self.set_status("ERROR")
                        self.set_response(
                            "Speech engine unavailable (FLAC encoder missing). "
                            "Type your command below, or reinstall/rebuild Atlas."
                        )
                        self._show_controls_for_input()
                    elif data:
                        # If a wake word is present, strip it and run the rest.
                        # Otherwise treat the whole utterance as the command —
                        # STT mishears "atlas" too often to require it on a
                        # single-user desktop, and dropping commands silently is
                        # exactly what makes Atlas feel "deaf".
                        command = self._extract_command_after_wake_word(data)
                        if command is None:
                            command = data.strip()
                        if command:
                            self.set_response(f"You: {command}")
                            self._execute(command)
                        else:
                            # Wake word said with no command after it.
                            self.set_status("STANDBY")
                            self.set_response("Yes? Go ahead.")
                            if self.continuous_listening and not self.is_listening:
                                self.after(500, self._auto_listen)
                    else:
                        self.set_status("STANDBY")
                        if self.continuous_listening:
                            self.set_response(f"Waiting for '{ASSISTANT_NAME}'...")
                            self.after(500, self._auto_listen)
                        else:
                            self.set_response("I didn't catch that. Try again.")
                
                elif action == 'response':
                    self.set_status("STANDBY")
                    if data:
                        self.set_response(data)
                    
                    # Auto-restart listening in continuous mode
                    if self.continuous_listening and not self.is_listening:
                        self.after(2000, self._auto_listen)
                
        except queue.Empty:
            pass
        
        self.after(100, self._process_queue)
    
    def _auto_listen(self):
        """Auto-start listening in continuous mode"""
        if self.continuous_listening and not self.is_listening and not self.controls_visible:
            self._start_listening()
    
    def on_assistant_ready(self):
        """Called when assistant is ready"""
        self.set_status("ONLINE")
        
        # Update instructions to show continuous mode is ON
        self.canvas.itemconfig(self.instructions_display,
            text=f"Say '{ASSISTANT_NAME}' + command  |  C: Mode (ON)  |  ESC: Exit")
        
        # Greet user
        if self.assistant:
            greeting = self.assistant.greet()
            self.set_response(greeting)
            
            # Start continuous listening after greeting
            if self.continuous_listening:
                self.after(3000, self._auto_listen)
    
    def destroy(self):
        """Clean up on close"""
        self.animation_running = False
        super().destroy()
