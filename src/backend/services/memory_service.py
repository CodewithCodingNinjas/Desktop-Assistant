"""
AI Memory Service - Learn and remember user preferences
"""
import json
import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path
from collections import Counter, defaultdict

logger = logging.getLogger(__name__)


class MemoryService:
    """Remember user preferences and learn from interactions"""
    
    def __init__(self, memory_file: str = None):
        """
        Initialize memory service
        
        Args:
            memory_file: Path to store memory data
        """
        if memory_file is None:
            # Store in user's app data folder
            app_data = os.getenv('APPDATA', os.path.expanduser('~'))
            memory_dir = Path(app_data) / 'Atlas'
            memory_dir.mkdir(parents=True, exist_ok=True)
            memory_file = str(memory_dir / 'memory.json')
        
        self.memory_file = memory_file
        self.memory = self._load_memory()
    
    def _load_memory(self) -> Dict:
        """Load memory from file"""
        default_memory = {
            'user': {
                'name': None,
                'preferences': {},
            },
            'commands': {
                'history': [],  # Last 100 commands
                'frequency': {},  # Command frequency counter
                'shortcuts': {},  # User-defined shortcuts
            },
            'apps': {
                'frequently_used': {},  # App usage counter
                'custom_paths': {},  # Custom app paths
            },
            'contacts': {},  # Contact names and details
            'notes': [],  # User notes
            'reminders': [],  # Active reminders
            'settings': {
                'volume_default': 50,
                'brightness_default': 70,
                'language': 'en',
                'voice_speed': 150,
            },
            'learning': {
                'corrections': {},  # Command corrections
                'patterns': {},  # Learned patterns
            },
            'stats': {
                'total_commands': 0,
                'session_count': 0,
                'first_use': None,
                'last_use': None,
            }
        }
        
        try:
            if os.path.exists(self.memory_file):
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    for key in default_memory:
                        if key not in loaded:
                            loaded[key] = default_memory[key]
                    return loaded
        except Exception as e:
            logger.error(f"Failed to load memory: {e}")
        
        return default_memory
    
    def _save_memory(self):
        """Save memory to file"""
        try:
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to save memory: {e}")
    
    # ===== User Management =====
    
    def set_user_name(self, name: str):
        """Set user's name"""
        self.memory['user']['name'] = name
        self._save_memory()
    
    def get_user_name(self) -> Optional[str]:
        """Get user's name"""
        return self.memory['user'].get('name')
    
    def set_preference(self, key: str, value: Any):
        """Set a user preference"""
        self.memory['user']['preferences'][key] = value
        self._save_memory()
    
    def get_preference(self, key: str, default: Any = None) -> Any:
        """Get a user preference"""
        return self.memory['user']['preferences'].get(key, default)
    
    # ===== Command Learning =====
    
    def record_command(self, command: str, success: bool = True):
        """
        Record a command for learning
        
        Args:
            command: The command that was executed
            success: Whether command was successful
        """
        # Update history (keep last 100)
        self.memory['commands']['history'].append({
            'command': command,
            'success': success,
            'timestamp': datetime.now().isoformat()
        })
        self.memory['commands']['history'] = self.memory['commands']['history'][-100:]
        
        # Update frequency
        cmd_key = command.lower().strip()
        if cmd_key not in self.memory['commands']['frequency']:
            self.memory['commands']['frequency'][cmd_key] = 0
        self.memory['commands']['frequency'][cmd_key] += 1
        
        # Update stats
        self.memory['stats']['total_commands'] += 1
        self.memory['stats']['last_use'] = datetime.now().isoformat()
        if not self.memory['stats']['first_use']:
            self.memory['stats']['first_use'] = datetime.now().isoformat()
        
        self._save_memory()
    
    def get_frequent_commands(self, count: int = 10) -> List[str]:
        """Get most frequently used commands"""
        freq = self.memory['commands']['frequency']
        sorted_cmds = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return [cmd for cmd, _ in sorted_cmds[:count]]
    
    def add_shortcut(self, shortcut: str, full_command: str):
        """
        Add a command shortcut
        
        Args:
            shortcut: Short phrase to trigger
            full_command: Full command to execute
        """
        self.memory['commands']['shortcuts'][shortcut.lower()] = full_command
        self._save_memory()
    
    def get_shortcut(self, shortcut: str) -> Optional[str]:
        """Get full command for a shortcut"""
        return self.memory['commands']['shortcuts'].get(shortcut.lower())
    
    def expand_shortcuts(self, command: str) -> str:
        """Expand any shortcuts in the command"""
        for shortcut, full in self.memory['commands']['shortcuts'].items():
            if shortcut in command.lower():
                return command.lower().replace(shortcut, full)
        return command
    
    # ===== App Learning =====
    
    def record_app_usage(self, app_name: str):
        """Record app usage for frequency tracking"""
        app_key = app_name.lower()
        if app_key not in self.memory['apps']['frequently_used']:
            self.memory['apps']['frequently_used'][app_key] = 0
        self.memory['apps']['frequently_used'][app_key] += 1
        self._save_memory()
    
    def get_frequent_apps(self, count: int = 5) -> List[str]:
        """Get most frequently used apps"""
        apps = self.memory['apps']['frequently_used']
        sorted_apps = sorted(apps.items(), key=lambda x: x[1], reverse=True)
        return [app for app, _ in sorted_apps[:count]]
    
    def set_custom_app_path(self, app_name: str, path: str):
        """Set custom path for an app"""
        self.memory['apps']['custom_paths'][app_name.lower()] = path
        self._save_memory()
    
    def get_custom_app_path(self, app_name: str) -> Optional[str]:
        """Get custom path for an app"""
        return self.memory['apps']['custom_paths'].get(app_name.lower())
    
    # ===== Corrections & Learning =====
    
    def learn_correction(self, wrong: str, correct: str):
        """
        Learn a correction for future reference
        
        Args:
            wrong: What was said/typed incorrectly
            correct: What should be done instead
        """
        self.memory['learning']['corrections'][wrong.lower()] = correct
        self._save_memory()
    
    def get_correction(self, command: str) -> Optional[str]:
        """Get a learned correction if available"""
        return self.memory['learning']['corrections'].get(command.lower())
    
    def apply_learning(self, command: str) -> str:
        """Apply all learned corrections and shortcuts"""
        # First check for corrections
        correction = self.get_correction(command)
        if correction:
            return correction
        
        # Then expand shortcuts
        return self.expand_shortcuts(command)
    
    # ===== Settings =====
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get a setting value"""
        return self.memory['settings'].get(key, default)
    
    def set_setting(self, key: str, value: Any):
        """Set a setting value"""
        self.memory['settings'][key] = value
        self._save_memory()
    
    # ===== Contacts =====
    
    def add_contact(self, name: str, details: Dict):
        """Add a contact"""
        self.memory['contacts'][name.lower()] = {
            'name': name,
            **details
        }
        self._save_memory()
    
    def get_contact(self, name: str) -> Optional[Dict]:
        """Get contact by name"""
        return self.memory['contacts'].get(name.lower())
    
    def search_contacts(self, query: str) -> List[Dict]:
        """Search contacts by name"""
        results = []
        query = query.lower()
        for key, contact in self.memory['contacts'].items():
            if query in key or query in contact.get('name', '').lower():
                results.append(contact)
        return results
    
    # ===== Notes =====
    
    def add_note(self, content: str, title: str = None):
        """Add a note"""
        note = {
            'id': len(self.memory['notes']) + 1,
            'title': title,
            'content': content,
            'created': datetime.now().isoformat()
        }
        self.memory['notes'].append(note)
        self._save_memory()
        return note
    
    def get_notes(self, count: int = 10) -> List[Dict]:
        """Get recent notes"""
        return self.memory['notes'][-count:]
    
    def search_notes(self, query: str) -> List[Dict]:
        """Search notes"""
        query = query.lower()
        return [n for n in self.memory['notes'] 
                if query in n.get('content', '').lower() 
                or query in (n.get('title') or '').lower()]
    
    # ===== Stats =====
    
    def get_stats(self) -> Dict:
        """Get usage statistics"""
        return self.memory['stats']
    
    def new_session(self):
        """Record new session"""
        self.memory['stats']['session_count'] += 1
        self._save_memory()
    
    # ===== Suggestions =====
    
    def suggest_command(self, partial: str) -> List[str]:
        """
        Suggest commands based on partial input
        
        Args:
            partial: Partial command input
            
        Returns:
            List of suggested completions
        """
        suggestions = []
        partial = partial.lower()
        
        # Check history for matching commands
        for item in reversed(self.memory['commands']['history']):
            cmd = item['command'].lower()
            if cmd.startswith(partial) and cmd not in suggestions:
                suggestions.append(item['command'])
            if len(suggestions) >= 5:
                break
        
        # Add frequent commands that match
        for cmd in self.get_frequent_commands(20):
            if partial in cmd and cmd not in suggestions:
                suggestions.append(cmd)
            if len(suggestions) >= 10:
                break
        
        return suggestions
    
    def clear_memory(self, section: str = None):
        """
        Clear memory data
        
        Args:
            section: Specific section to clear, or None for all
        """
        if section and section in self.memory:
            if isinstance(self.memory[section], dict):
                self.memory[section] = {}
            elif isinstance(self.memory[section], list):
                self.memory[section] = []
        else:
            # Reset to defaults
            self.memory = self._load_memory()
        
        self._save_memory()
