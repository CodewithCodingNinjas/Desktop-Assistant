"""
Custom UI Components for Atlas Assistant
"""
import customtkinter as ctk
from PIL import Image, ImageDraw
import math
from typing import Callable, Optional
from ..styles import COLORS, FONTS


class AnimatedButton(ctk.CTkButton):
    """Button with hover animation"""
    
    def __init__(self, master, **kwargs):
        # Set default styling
        kwargs.setdefault('fg_color', COLORS['primary'])
        kwargs.setdefault('hover_color', COLORS['primary_hover'])
        kwargs.setdefault('text_color', COLORS['bg_dark'])
        kwargs.setdefault('corner_radius', 12)
        kwargs.setdefault('height', 40)
        kwargs.setdefault('font', (FONTS['family'], FONTS['body_size'], 'bold'))
        super().__init__(master, **kwargs)


class IconButton(ctk.CTkButton):
    """Circular icon button"""
    
    def __init__(self, master, icon: str = "", size: int = 40, **kwargs):
        kwargs.setdefault('text', icon)
        kwargs.setdefault('width', size)
        kwargs.setdefault('height', size)
        kwargs.setdefault('corner_radius', size // 2)
        kwargs.setdefault('fg_color', COLORS['bg_card'])
        kwargs.setdefault('hover_color', COLORS['bg_hover'])
        kwargs.setdefault('text_color', COLORS['text'])
        kwargs.setdefault('font', (FONTS['family'], size // 2))
        super().__init__(master, **kwargs)


class StatusIndicator(ctk.CTkFrame):
    """Animated status indicator"""
    
    def __init__(self, master, size: int = 12, **kwargs):
        super().__init__(master, width=size, height=size, 
                        corner_radius=size//2, **kwargs)
        self.size = size
        self.status = "idle"
        self._animating = False
        self.set_status("idle")
    
    def set_status(self, status: str):
        """Set status: idle, listening, speaking, thinking"""
        self.status = status
        color = COLORS.get(status, COLORS['idle'])
        self.configure(fg_color=color)
        
        if status in ["listening", "speaking", "thinking"]:
            self._start_pulse()
        else:
            self._stop_pulse()
    
    def _start_pulse(self):
        if self._animating:
            return
        self._animating = True
        self._pulse()
    
    def _stop_pulse(self):
        self._animating = False
    
    def _pulse(self):
        if not self._animating:
            return
        # Simple pulse animation by toggling opacity
        current = self.cget('fg_color')
        color = COLORS.get(self.status, COLORS['idle'])
        self.after(500, self._pulse)


class GlassCard(ctk.CTkFrame):
    """Glass-morphism style card"""
    
    def __init__(self, master, **kwargs):
        kwargs.setdefault('fg_color', COLORS['bg_card'])
        kwargs.setdefault('corner_radius', 16)
        kwargs.setdefault('border_width', 1)
        kwargs.setdefault('border_color', COLORS['border'])
        super().__init__(master, **kwargs)


class MessageBubble(ctk.CTkFrame):
    """Chat message bubble"""
    
    def __init__(self, master, message: str, is_user: bool = False, **kwargs):
        bg_color = COLORS['primary'] if is_user else COLORS['bg_card']
        text_color = COLORS['bg_dark'] if is_user else COLORS['text']
        
        super().__init__(master, fg_color=bg_color, corner_radius=16, **kwargs)
        
        # Message label
        self.label = ctk.CTkLabel(
            self,
            text=message,
            text_color=text_color,
            font=(FONTS['family'], FONTS['body_size']),
            wraplength=350,
            justify='left' if not is_user else 'right',
            anchor='w' if not is_user else 'e'
        )
        self.label.pack(padx=16, pady=10)
    
    def update_message(self, message: str):
        self.label.configure(text=message)


class VoiceButton(ctk.CTkButton):
    """Large voice activation button with animation"""
    
    def __init__(self, master, command: Callable = None, **kwargs):
        self.is_active = False
        self._animation_id = None
        self._pulse_size = 0
        
        super().__init__(
            master,
            text="🎤",
            width=80,
            height=80,
            corner_radius=40,
            fg_color=COLORS['primary'],
            hover_color=COLORS['primary_hover'],
            text_color=COLORS['bg_dark'],
            font=(FONTS['family'], 32),
            command=command,
            **kwargs
        )
    
    def set_active(self, active: bool):
        """Set button active state"""
        self.is_active = active
        if active:
            self.configure(fg_color=COLORS['error'], hover_color=COLORS['error'])
            self._start_animation()
        else:
            self.configure(fg_color=COLORS['primary'], hover_color=COLORS['primary_hover'])
            self._stop_animation()
    
    def _start_animation(self):
        if self._animation_id:
            return
        self._animate()
    
    def _stop_animation(self):
        if self._animation_id:
            self.after_cancel(self._animation_id)
            self._animation_id = None
    
    def _animate(self):
        if not self.is_active:
            return
        # Pulse effect placeholder
        self._animation_id = self.after(100, self._animate)


class QuickActionButton(ctk.CTkButton):
    """Small quick action button"""
    
    def __init__(self, master, text: str, icon: str = "", command: Callable = None, **kwargs):
        display_text = f"{icon} {text}" if icon else text
        super().__init__(
            master,
            text=display_text,
            width=100,
            height=36,
            corner_radius=10,
            fg_color=COLORS['bg_card'],
            hover_color=COLORS['bg_hover'],
            text_color=COLORS['text'],
            font=(FONTS['family'], FONTS['small_size']),
            command=command,
            **kwargs
        )


class ProgressRing(ctk.CTkFrame):
    """Circular progress indicator"""
    
    def __init__(self, master, size: int = 40, thickness: int = 4, **kwargs):
        super().__init__(master, width=size, height=size, 
                        fg_color='transparent', **kwargs)
        self.size = size
        self.thickness = thickness
        self.progress = 0
        self._animating = False
        
        self.canvas = ctk.CTkCanvas(
            self, 
            width=size, 
            height=size,
            bg=COLORS['bg_dark'],
            highlightthickness=0
        )
        self.canvas.pack()
        self._draw()
    
    def _draw(self):
        self.canvas.delete("all")
        pad = self.thickness
        
        # Background ring
        self.canvas.create_oval(
            pad, pad, self.size - pad, self.size - pad,
            outline=COLORS['bg_card'],
            width=self.thickness
        )
        
        # Progress arc
        if self.progress > 0:
            self.canvas.create_arc(
                pad, pad, self.size - pad, self.size - pad,
                start=90,
                extent=-360 * (self.progress / 100),
                outline=COLORS['primary'],
                width=self.thickness,
                style='arc'
            )
    
    def set_progress(self, value: int):
        self.progress = max(0, min(100, value))
        self._draw()
    
    def start_indeterminate(self):
        self._animating = True
        self._rotate()
    
    def stop_indeterminate(self):
        self._animating = False
    
    def _rotate(self):
        if not self._animating:
            return
        self.progress = (self.progress + 5) % 100
        self._draw()
        self.after(50, self._rotate)


class SliderControl(ctk.CTkFrame):
    """Labeled slider control"""
    
    def __init__(self, master, label: str, icon: str = "", 
                 from_: int = 0, to: int = 100, 
                 command: Callable = None, **kwargs):
        super().__init__(master, fg_color='transparent', **kwargs)
        
        # Header
        header = ctk.CTkFrame(self, fg_color='transparent')
        header.pack(fill='x', pady=(0, 5))
        
        ctk.CTkLabel(
            header,
            text=f"{icon} {label}" if icon else label,
            font=(FONTS['family'], FONTS['small_size']),
            text_color=COLORS['text_secondary']
        ).pack(side='left')
        
        self.value_label = ctk.CTkLabel(
            header,
            text="0%",
            font=(FONTS['family'], FONTS['small_size']),
            text_color=COLORS['text']
        )
        self.value_label.pack(side='right')
        
        # Slider
        self.slider = ctk.CTkSlider(
            self,
            from_=from_,
            to=to,
            height=16,
            progress_color=COLORS['primary'],
            button_color=COLORS['primary'],
            button_hover_color=COLORS['primary_hover'],
            fg_color=COLORS['bg_card'],
            command=self._on_change
        )
        self.slider.pack(fill='x')
        
        self.command = command
    
    def _on_change(self, value):
        self.value_label.configure(text=f"{int(value)}%")
        if self.command:
            self.command(int(value))
    
    def set_value(self, value: int):
        self.slider.set(value)
        self.value_label.configure(text=f"{value}%")
    
    def get_value(self) -> int:
        return int(self.slider.get())
