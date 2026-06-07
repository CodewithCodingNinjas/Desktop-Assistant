"""
Event system for communication between backend and frontend
"""
from typing import Callable, Dict, List, Any
from dataclasses import dataclass
from enum import Enum, auto
import threading


class EventType(Enum):
    """Event types for the application"""
    # Speech Events
    LISTENING_STARTED = auto()
    LISTENING_STOPPED = auto()
    SPEECH_RECOGNIZED = auto()
    SPEECH_ERROR = auto()
    
    # Assistant Events
    ASSISTANT_SPEAKING = auto()
    ASSISTANT_DONE_SPEAKING = auto()
    ASSISTANT_THINKING = auto()
    ASSISTANT_READY = auto()
    
    # Command Events
    COMMAND_RECEIVED = auto()
    COMMAND_EXECUTED = auto()
    COMMAND_FAILED = auto()
    
    # System Events
    VOLUME_CHANGED = auto()
    BRIGHTNESS_CHANGED = auto()
    APP_OPENED = auto()
    APP_CLOSED = auto()
    WINDOW_ACTION = auto()
    
    # Status Events
    STATUS_UPDATE = auto()
    ERROR = auto()
    WARNING = auto()
    INFO = auto()


@dataclass
class Event:
    """Event data container"""
    type: EventType
    data: Any = None
    message: str = ""


class EventBus:
    """
    Central event bus for communication between components
    Thread-safe singleton implementation
    """
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._lock = threading.Lock()
        self._initialized = True
    
    def subscribe(self, event_type: EventType, callback: Callable):
        """Subscribe to an event type"""
        with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            if callback not in self._subscribers[event_type]:
                self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: EventType, callback: Callable):
        """Unsubscribe from an event type"""
        with self._lock:
            if event_type in self._subscribers:
                if callback in self._subscribers[event_type]:
                    self._subscribers[event_type].remove(callback)
    
    def emit(self, event: Event):
        """Emit an event to all subscribers"""
        with self._lock:
            subscribers = self._subscribers.get(event.type, []).copy()
        
        for callback in subscribers:
            try:
                callback(event)
            except Exception as e:
                print(f"Error in event handler: {e}")
    
    def emit_simple(self, event_type: EventType, message: str = "", data: Any = None):
        """Convenience method to emit events"""
        self.emit(Event(type=event_type, message=message, data=data))


# Global event bus instance
event_bus = EventBus()
