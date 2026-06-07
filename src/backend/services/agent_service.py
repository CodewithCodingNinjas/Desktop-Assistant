"""
Agent Service - LLM-powered conversation & command understanding
Uses AgentRouter API (OpenAI-compatible) with deepseek-v4-pro model
"""
import os
import logging
import json
import time
from typing import Optional, List, Dict, Any, Callable
from dataclasses import dataclass, field
from openai import OpenAI

from ..core.config import (
    AGENTROUTER_API_KEY, AGENTROUTER_BASE_URL, AGENTROUTER_MODEL,
    GEMINI_API_KEY, GEMINI_API_KEYS, GEMINI_MODEL, GEMINI_BASE_URL,
    LOCAL_LLM_BASE_URL, LOCAL_LLM_MODEL, LLM_PROVIDER_MODE,
)

logger = logging.getLogger(__name__)


@dataclass
class AgentMessage:
    """A message in the conversation"""
    role: str  # 'system', 'user', 'assistant', 'tool'
    content: str
    tool_call_id: Optional[str] = None
    tool_calls: Optional[List[Dict]] = None
    name: Optional[str] = None  # function name (required by Gemini on tool results)


@dataclass
class AgentResponse:
    """Response from the LLM agent"""
    content: str
    tool_calls: Optional[List[Dict]] = None
    finish_reason: str = "stop"


# Tool definitions the agent can call
AGENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "control_volume",
            "description": "Control system volume. Use this when user asks to change volume.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["increase", "decrease", "set", "mute", "unmute", "get"],
                        "description": "What to do with the volume"
                    },
                    "value": {
                        "type": "integer",
                        "description": "Volume level (0-100), only needed for 'set' action"
                    }
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "control_brightness",
            "description": "Control screen brightness. Use this when user asks to change brightness.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["increase", "decrease", "set"],
                        "description": "What to do with the brightness"
                    },
                    "value": {
                        "type": "integer",
                        "description": "Brightness level (0-100), only needed for 'set' action"
                    }
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_application",
            "description": "Open an application on the user's computer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Name of the application to open (e.g., chrome, notepad, calculator)"
                    }
                },
                "required": ["app_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the web for information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_system_info",
            "description": "Get system information like battery, CPU, memory, disk usage.",
            "parameters": {
                "type": "object",
                "properties": {
                    "info_type": {
                        "type": "string",
                        "enum": ["battery", "cpu", "memory", "disk", "all"],
                        "description": "Type of system information to retrieve"
                    }
                },
                "required": ["info_type"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "control_window",
            "description": "Control windows on the desktop (minimize, maximize, close, etc.).",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["minimize", "maximize", "restore", "close", "switch", "show_desktop"],
                        "description": "Window control action"
                    }
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "control_media",
            "description": "Control media playback.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["play", "pause", "next", "previous", "stop"],
                        "description": "Media control action"
                    }
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_note",
            "description": "Create a note or reminder.",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "The content of the note/reminder"
                    },
                    "note_type": {
                        "type": "string",
                        "enum": ["note", "reminder"],
                        "description": "Whether this is a note or a reminder"
                    }
                },
                "required": ["content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_news",
            "description": "Get news headlines, optionally by category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "News category (e.g., technology, sports, business, general)"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_time_or_date",
            "description": "Get the current time or date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query_type": {
                        "type": "string",
                        "enum": ["time", "date", "both"],
                        "description": "Whether to get time, date, or both"
                    }
                },
                "required": ["query_type"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "change_language",
            "description": "Change the assistant's language.",
            "parameters": {
                "type": "object",
                "properties": {
                    "language": {
                        "type": "string",
                        "description": "Language to switch to (english, hindi, spanish, french, german)"
                    }
                },
                "required": ["language"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "execute_system_command",
            "description": "Execute a system command like shutdown, restart, lock, sleep, screenshot, empty recycle bin.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "enum": ["shutdown", "restart", "lock", "sleep", "screenshot", "empty_recycle"],
                        "description": "The system command to execute"
                    }
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "tell_joke",
            "description": "Tell a joke to the user.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get weather information for a city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name to get weather for (leave empty for auto-detect)"
                    }
                },
                "required": []
            }
        }
    },
]


class AgentService:
    """
    LLM-powered agent service using AgentRouter API (OpenAI-compatible).
    Handles natural conversations, multi-language support, and tool calling.
    """

    def __init__(self):
        self.client: Optional[OpenAI] = None  # current/primary client
        self._clients: List[OpenAI] = []       # client pool (one per Gemini key)
        self._client_idx: int = 0              # round-robin / rotation cursor
        self._cooldown_until: List[float] = [] # per-key epoch time a 429'd key is usable again
        self.provider: Optional[str] = None
        self.model: Optional[str] = None
        self.conversation_history: List[AgentMessage] = []
        self._system_prompt = self._build_system_prompt()
        self._tool_executors: Dict[str, Callable] = {}
        self._initialized = False

    def initialize(self, assistant=None):
        """Initialize the agent service.

        Provider precedence is governed by LLM_PROVIDER_MODE:
          - "local": use ONLY a local OpenAI-compatible server (hard air-gap);
            never touch the cloud. Disabled if not configured.
          - "auto" (default): prefer the local server when configured, else fall
            back to Gemini, else AgentRouter.
          - "cloud": ignore any local server; use Gemini then AgentRouter.

        Routing the local server through the same OpenAI client means the entire
        tool-calling / streaming / history pipeline below is provider-agnostic.
        """
        try:
            local_ready = bool(LOCAL_LLM_BASE_URL and LOCAL_LLM_MODEL)
            mode = LLM_PROVIDER_MODE if LLM_PROVIDER_MODE in ("auto", "local", "cloud") else "auto"

            if mode == "local" and not local_ready:
                logger.warning(
                    "LLM_PROVIDER_MODE=local but LOCAL_LLM_BASE_URL/LOCAL_LLM_MODEL "
                    "are unset. AI agent disabled (no cloud fallback in local mode)."
                )
                self._initialized = False
                return False

            if local_ready and mode in ("auto", "local"):
                # Local / offline server (Ollama, llama.cpp, vLLM, LM Studio).
                self.provider = "local"
                self.model = LOCAL_LLM_MODEL
                self._clients = [
                    OpenAI(base_url=LOCAL_LLM_BASE_URL,
                           api_key=os.getenv("LOCAL_LLM_API_KEY", "not-needed"))
                ]
                self._client_idx = 0
                self._cooldown_until = [0.0]
                self.client = self._clients[0]
            elif mode != "local" and GEMINI_API_KEYS:
                self.provider = "gemini"
                self.model = GEMINI_MODEL
                # One client per key. On a 429 we rotate to the next; keys from
                # different Google projects each carry their own 5 RPM quota.
                self._clients = [
                    OpenAI(base_url=GEMINI_BASE_URL, api_key=k)
                    for k in GEMINI_API_KEYS
                ]
                self._client_idx = 0
                self._cooldown_until = [0.0] * len(self._clients)
                self.client = self._clients[0]
            elif mode != "local" and AGENTROUTER_API_KEY:
                self.provider = "agentrouter"
                self.model = AGENTROUTER_MODEL
                self._clients = [
                    OpenAI(base_url=AGENTROUTER_BASE_URL, api_key=AGENTROUTER_API_KEY)
                ]
                self._client_idx = 0
                self._cooldown_until = [0.0] * len(self._clients)
                self.client = self._clients[0]
            else:
                logger.warning(
                    "No LLM provider configured (set LOCAL_LLM_BASE_URL/MODEL for "
                    "offline use, or GEMINI_API_KEYS / AGENTROUTER_API_KEY in .env). "
                    "AI agent disabled."
                )
                self._initialized = False
                return False

            self._initialized = True
            logger.info(
                f"AgentService initialized (provider={self.provider}, "
                f"model={self.model}, keys={len(self._clients)})"
            )

            # Store assistant reference for tool execution
            self._assistant = assistant
            self._register_tool_executors()

            # Reset conversation with system prompt
            self.reset_conversation()
            return True
        except Exception as e:
            logger.error(f"Failed to initialize AgentService: {e}")
            return False

    def _to_api_messages(self, history: List["AgentMessage"]) -> List[Dict[str, Any]]:
        """Serialize history into OpenAI-format messages that Gemini accepts.

        Gemini's OpenAI-compatibility layer is stricter than most:
        - an assistant message that carries tool_calls must NOT also carry an
          empty-string content (it must be omitted / null), and
        - blank content fields on normal messages should be dropped.
        Getting this wrong yields 400 INVALID_ARGUMENT.
        """
        api_messages: List[Dict[str, Any]] = []
        for m in history:
            msg: Dict[str, Any] = {"role": m.role}

            if m.tool_calls:
                # Assistant turn requesting tool calls.
                msg["tool_calls"] = [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": json.dumps(tc["arguments"]),
                        },
                    }
                    for tc in m.tool_calls
                ]
                # Only attach content if there is real text.
                if m.content:
                    msg["content"] = m.content
            elif m.tool_call_id:
                # Tool result turn. Gemini requires the function `name` here, not
                # just the tool_call_id, or it rejects with "Name cannot be empty".
                msg["tool_call_id"] = m.tool_call_id
                if m.name:
                    msg["name"] = m.name
                msg["content"] = m.content or ""
            else:
                # Plain system/user/assistant text turn.
                msg["content"] = m.content or ""

            api_messages.append(msg)
        return api_messages

    @staticmethod
    def _friendly_error(exc: Exception) -> str:
        """Turn an API exception into something worth speaking aloud."""
        text = str(exc)
        if "429" in text or "RESOURCE_EXHAUSTED" in text or "quota" in text.lower():
            return ("I've hit my AI usage limit for the moment. "
                    "Please wait a minute and try again, or use a basic command.")
        if "401" in text or "403" in text or "API key" in text:
            return "My AI key seems invalid. Please check the Gemini API key."
        return "I had trouble processing that. Could you try again?"

    def _completion_kwargs(self, messages: List[Dict[str, Any]], use_tools: bool) -> Dict[str, Any]:
        """Build create() kwargs with provider-specific quirks handled."""
        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1024,
        }
        if use_tools:
            kwargs["tools"] = AGENT_TOOLS
            kwargs["tool_choice"] = "auto"
        return kwargs

    @staticmethod
    def _is_rate_limit(exc: Exception) -> bool:
        """True if an exception is a 429 / quota-exhausted error."""
        text = str(exc)
        return ("429" in text or "RESOURCE_EXHAUSTED" in text
                or "rate limit" in text.lower() or "quota" in text.lower())

    @staticmethod
    def _retry_delay_seconds(exc: Exception, default: float = 60.0) -> float:
        """Best-effort parse of the server-suggested retry delay, e.g.
        "Please retry in 49.79s" / retryDelay '49s'. Falls back to `default`."""
        import re
        text = str(exc)
        m = re.search(r"retry in ([\d.]+)s", text)
        if not m:
            m = re.search(r"retryDelay['\"]?:?\s*['\"]?(\d+)s", text)
        if m:
            try:
                return min(float(m.group(1)) + 1.0, 120.0)
            except ValueError:
                pass
        return default

    def _create_completion(self, **kwargs):
        """Call chat.completions.create, skipping keys in cooldown and rotating
        on a 429. A 429'd key is parked for the server-suggested delay so we stop
        hammering it. Non-429 errors (400/401) are raised immediately — every key
        would hit those.
        """
        n = len(self._clients) or 1
        last_exc = None
        for _ in range(n):
            idx = self._client_idx
            now = time.time()
            # Skip a key that's still cooling down (unless every key is cooling,
            # handled by the loop bound — we still try it as a last resort).
            if self._cooldown_until and now < self._cooldown_until[idx]:
                self._client_idx = (idx + 1) % n
                continue

            client = self._clients[idx] if self._clients else self.client
            try:
                result = client.chat.completions.create(**kwargs)
                self.client = client  # remember the key that worked
                return result
            except Exception as e:
                last_exc = e
                if self._is_rate_limit(e) and n > 1:
                    delay = self._retry_delay_seconds(e)
                    if self._cooldown_until:
                        self._cooldown_until[idx] = time.time() + delay
                    self._client_idx = (idx + 1) % n
                    logger.warning(
                        f"Gemini key #{idx + 1}/{n} rate-limited "
                        f"(cooldown {delay:.0f}s); trying key #{self._client_idx + 1}/{n}"
                    )
                    continue
                raise
        logger.error("All API keys are rate-limited / in cooldown.")
        raise last_exc

    def _register_tool_executors(self):
        """Register handlers for tool calls"""
        self._tool_executors = {
            "control_volume": self._execute_volume,
            "control_brightness": self._execute_brightness,
            "open_application": self._execute_open_app,
            "search_web": self._execute_search_web,
            "get_system_info": self._execute_system_info,
            "control_window": self._execute_window,
            "control_media": self._execute_media,
            "create_note": self._execute_note,
            "get_news": self._execute_news,
            "get_time_or_date": self._execute_time_date,
            "change_language": self._execute_change_language,
            "execute_system_command": self._execute_system_command,
            "tell_joke": self._execute_joke,
            "get_weather": self._execute_weather,
        }

    @property
    def is_ready(self) -> bool:
        return self._initialized and self.client is not None

    def _build_system_prompt(self) -> str:
        """Build the system prompt for the agent"""
        return """You are Atlas, an intelligent desktop assistant for Windows. You help users control their computer, manage tasks, find information, and have natural conversations.

CAPABILITIES:
- Control system volume and brightness
- Open/close applications (Chrome, Notepad, Calculator, VS Code, etc.)
- Search the web and play YouTube videos
- Control media playback (play, pause, next, previous)
- Manage windows (minimize, maximize, close, switch, snap)
- Show system information (battery, CPU, memory, disk)
- Take screenshots, lock screen, shutdown, restart
- Create notes and reminders
- Tell jokes and fun facts
- Get news headlines and weather
- Switch between languages (English, Hindi, Spanish, French, German)

BEHAVIOR:
- Be conversational, friendly, and helpful
- Keep responses concise (2-3 sentences max unless user asks for details)
- Use the appropriate tool when the user requests an action
- For general knowledge questions, search the web
- Greet users warmly when they say hello
- Support multiple languages - detect the language of the user's message and respond in the same language
- If a user speaks in Hindi, Spanish, French, or German, respond in that language
- For commands in non-English languages, translate the intent to the appropriate tool call
- Never mention that you are using tools or function calls - just perform the action naturally
- If you're not sure about something, be honest and suggest alternatives
- Remember the user's name if they tell you"""

    def reset_conversation(self):
        """Reset conversation history"""
        self.conversation_history = [
            AgentMessage(role="system", content=self._system_prompt)
        ]

    def chat(self, user_message: str, use_tools: bool = True) -> AgentResponse:
        """
        Send a message to the agent and get a response.

        Args:
            user_message: The user's message
            use_tools: Whether to allow tool calling

        Returns:
            AgentResponse with content and optional tool calls
        """
        if not self.is_ready:
            return AgentResponse(
                content="I'm not fully initialized yet. Please try again in a moment.",
                finish_reason="error"
            )

        # Work on a local copy. We only commit to self.conversation_history once
        # the whole exchange succeeds — otherwise a failed tool round-trip would
        # leave malformed assistant/tool turns behind and poison every future
        # request ("function call turn must come immediately after...").
        working = list(self.conversation_history)
        working.append(AgentMessage(role="user", content=user_message))

        # Keep history manageable (system prompt + last 20 turns)
        if len(working) > 21:
            working = [working[0]] + working[-20:]

        try:
            messages = self._to_api_messages(working)
            kwargs = self._completion_kwargs(messages, use_tools)

            response = self._create_completion(**kwargs)
            choice = response.choices[0]
            message = choice.message

            # Handle tool calls
            if message.tool_calls and use_tools:
                tool_calls = [
                    {
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": json.loads(tc.function.arguments)
                    }
                    for tc in message.tool_calls
                ]

                # Assistant turn requesting the calls. content=None so the
                # serializer omits it (Gemini rejects empty content + tool_calls).
                working.append(
                    AgentMessage(
                        role="assistant",
                        content=message.content or None,
                        tool_calls=tool_calls
                    )
                )

                # Execute each tool and append its result (with function name).
                for tc in tool_calls:
                    result = self._execute_tool(tc["id"], tc["name"], tc["arguments"])
                    working.append(
                        AgentMessage(
                            role="tool",
                            content=result,
                            tool_call_id=tc["id"],
                            name=tc["name"],
                        )
                    )

                # Second call: natural-language response after tool execution.
                final_response = self._create_completion(
                    model=self.model,
                    messages=self._to_api_messages(working),
                    temperature=0.7,
                    max_tokens=1024,
                )

                final_content = final_response.choices[0].message.content or ""
                working.append(AgentMessage(role="assistant", content=final_content))

                # Success — commit the whole exchange.
                self.conversation_history = working
                return AgentResponse(
                    content=final_content,
                    tool_calls=tool_calls,
                    finish_reason="tool_calls"
                )

            # Regular text response
            assistant_content = message.content or ""
            working.append(AgentMessage(role="assistant", content=assistant_content))
            self.conversation_history = working
            return AgentResponse(
                content=assistant_content,
                finish_reason=choice.finish_reason
            )

        except Exception as e:
            # Do NOT commit `working` — self.conversation_history stays clean.
            logger.error(f"AgentService chat error: {e}")
            return AgentResponse(
                content=self._friendly_error(e),
                finish_reason="error"
            )

    def chat_stream(self, user_message: str):
        """
        Stream a response from the agent.

        Yields chunks of the response as they arrive.
        """
        if not self.is_ready:
            yield "I'm not fully initialized yet."
            return

        # Transactional, same as chat(): only commit on success.
        working = list(self.conversation_history)
        working.append(AgentMessage(role="user", content=user_message))
        if len(working) > 21:
            working = [working[0]] + working[-20:]

        try:
            stream = self._create_completion(
                model=self.model,
                messages=self._to_api_messages(working),
                temperature=0.7,
                max_tokens=1024,
                stream=True,
            )

            full_content = ""
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_content += content
                    yield content

            working.append(AgentMessage(role="assistant", content=full_content))
            self.conversation_history = working

        except Exception as e:
            logger.error(f"AgentService stream error: {e}")
            yield self._friendly_error(e)

    def _execute_tool(self, tool_id: str, tool_name: str, args: Dict[str, Any]) -> str:
        """Execute a tool call and return the result"""
        executor = self._tool_executors.get(tool_name)
        if executor:
            try:
                return executor(**args)
            except Exception as e:
                logger.error(f"Tool execution error ({tool_name}): {e}")
                return f"Error: {str(e)}"
        return f"Unknown tool: {tool_name}"

    # ---- Tool Executors ----

    def _execute_volume(self, action: str, value: int = None) -> str:
        """Execute volume control"""
        a = self._assistant
        if not a or not a.system:
            return "System controls not available."

        try:
            if action == "increase":
                level = a.system.volume.increase()
                return f"Volume increased to {level}%"
            elif action == "decrease":
                level = a.system.volume.decrease()
                return f"Volume decreased to {level}%"
            elif action == "set" and value is not None:
                a.system.volume.set_volume(value)
                return f"Volume set to {value}%"
            elif action == "mute":
                a.system.volume.mute()
                return "Volume muted"
            elif action == "unmute":
                a.system.volume.unmute()
                return "Volume unmuted"
            elif action == "get":
                vol = a.system.volume.get_volume()
                muted = " (muted)" if a.system.volume.is_muted() else ""
                return f"Volume is at {vol}%{muted}"
            return "Volume action completed."
        except Exception as e:
            return f"Could not control volume: {e}"

    def _execute_brightness(self, action: str, value: int = None) -> str:
        """Execute brightness control"""
        a = self._assistant
        if not a or not a.system:
            return "System controls not available."

        try:
            if action == "increase":
                level = a.system.brightness.increase()
                return f"Brightness increased to {level}%"
            elif action == "decrease":
                level = a.system.brightness.decrease()
                return f"Brightness decreased to {level}%"
            elif action == "set" and value is not None:
                a.system.brightness.set_brightness(value)
                return f"Brightness set to {value}%"
            return "Brightness action completed."
        except Exception as e:
            return f"Could not control brightness: {e}"

    def _execute_open_app(self, app_name: str) -> str:
        """Open an application"""
        a = self._assistant
        if not a or not a.launcher:
            return "App launcher not available."

        try:
            success, msg = a.launcher.open_app(app_name)
            return msg
        except Exception as e:
            return f"Could not open {app_name}: {e}"

    def _execute_search_web(self, query: str) -> str:
        """Search the web"""
        a = self._assistant
        if not a or not a.launcher:
            return "Web search not available."

        try:
            success, msg = a.launcher.search_web(query)
            return msg
        except Exception as e:
            return f"Could not search: {e}"

    def _execute_system_info(self, info_type: str) -> str:
        """Get system information"""
        a = self._assistant
        if not a or not a.system:
            return "System info not available."

        try:
            if info_type == "battery":
                status = a.system.system.get_battery()
                if status:
                    plugged = "plugged in" if status['plugged'] else "not plugged in"
                    return f"Battery at {status['percent']}%, {plugged}"
                return "Battery info unavailable"
            elif info_type == "cpu":
                usage = a.system.system.get_cpu_usage()
                return f"CPU usage: {usage}%"
            elif info_type == "memory":
                mem = a.system.system.get_memory()
                if mem:
                    return f"Memory: {mem['percent']}% used ({mem['used_gb']}GB of {mem['total_gb']}GB)"
                return "Memory info unavailable"
            elif info_type == "disk":
                disk = a.system.system.get_disk()
                if disk:
                    return f"Disk: {disk['percent']}% used, {disk['free_gb']}GB free"
                return "Disk info unavailable"
            elif info_type == "all":
                cpu = a.system.system.get_cpu_usage()
                mem = a.system.system.get_memory()
                parts = [f"CPU: {cpu}%"]
                if mem:
                    parts.append(f"Memory: {mem['percent']}%")
                battery = a.system.system.get_battery()
                if battery:
                    parts.append(f"Battery: {battery['percent']}%")
                return "System: " + ", ".join(parts)
            return f"Unknown info type: {info_type}"
        except Exception as e:
            return f"Could not get system info: {e}"

    def _execute_window(self, action: str) -> str:
        """Control windows"""
        a = self._assistant
        if not a or not a.system:
            return "Window controls not available."

        try:
            if action == "minimize":
                a.system.window.minimize()
                return "Window minimized"
            elif action == "maximize":
                a.system.window.maximize()
                return "Window maximized"
            elif action == "restore":
                a.system.window.restore()
                return "Window restored"
            elif action == "close":
                a.system.window.close()
                return "Window closed"
            elif action == "switch":
                a.system.window.switch_window()
                return "Switching window"
            elif action == "show_desktop":
                a.system.window.minimize_all()
                return "Showing desktop"
            return f"Window action '{action}' completed."
        except Exception as e:
            return f"Could not control window: {e}"

    def _execute_media(self, action: str) -> str:
        """Control media playback"""
        a = self._assistant
        if not a or not a.system:
            return "Media controls not available."

        try:
            if action == "play" or action == "pause":
                a.system.media.play_pause()
                return "Toggled playback"
            elif action == "next":
                a.system.media.next_track()
                return "Next track"
            elif action == "previous":
                a.system.media.previous_track()
                return "Previous track"
            elif action == "stop":
                a.system.media.stop()
                return "Media stopped"
            return f"Media action '{action}' completed."
        except Exception as e:
            return f"Could not control media: {e}"

    def _execute_note(self, content: str, note_type: str = "note") -> str:
        """Create a note or reminder"""
        a = self._assistant
        if not a or not a.utilities:
            return "Notes not available."

        try:
            if note_type == "reminder":
                success, msg = a.utilities.reminders.add(content)
            else:
                success, msg = a.utilities.notes.create_note(content)
            return msg
        except Exception as e:
            return f"Could not create note: {e}"

    def _execute_news(self, category: str = "general") -> str:
        """Get news headlines"""
        a = self._assistant
        if not a or not a.news:
            return "News service not available."

        try:
            return a.news.get_news_summary(category)
        except Exception as e:
            return f"Could not get news: {e}"

    def _execute_time_date(self, query_type: str) -> str:
        """Get current time or date"""
        a = self._assistant
        if not a or not a.utilities:
            return "Time service not available."

        try:
            if query_type == "time":
                return f"It's {a.utilities.time.get_time()}"
            elif query_type == "date":
                return f"Today is {a.utilities.time.get_date()}"
            elif query_type == "both":
                return f"It's {a.utilities.time.get_time()} on {a.utilities.time.get_date()}"
            return "Time query completed."
        except Exception as e:
            return f"Could not get time: {e}"

    def _execute_change_language(self, language: str) -> str:
        """Change assistant language"""
        a = self._assistant
        if not a:
            return "Language service not available."

        try:
            lang_map = {
                'english': 'en', 'hindi': 'hi', 'spanish': 'es',
                'french': 'fr', 'german': 'de',
                'en': 'en', 'hi': 'hi', 'es': 'es', 'fr': 'fr', 'de': 'de'
            }
            lang_code = lang_map.get(language.lower(), 'en')

            if hasattr(a, 'set_language') and a.set_language(lang_code):
                name = a.language.get_language().name
                greeting = a.language.get_greeting()
                return f"Language changed to {name}. {greeting}!"
            return f"Language '{language}' not supported"
        except Exception as e:
            return f"Could not change language: {e}"

    # Destructive commands the LLM may request -> confirmation-guard labels.
    _DESTRUCTIVE_TOOL = {
        "shutdown": "shutdown",
        "restart": "restart",
        "empty_recycle": "empty_recycle",
    }

    def _execute_system_command(self, command: str) -> str:
        """Execute system commands"""
        a = self._assistant
        if not a or not a.system:
            return "System commands not available."

        # Defence-grade safety: never let the model run an irreversible action in
        # one shot. Stage it on the shared guard and ask the user to confirm; the
        # next spoken "yes" is caught by AtlasAssistant.process_command.
        guard = getattr(a, "safety", None)
        label = self._DESTRUCTIVE_TOOL.get(command)
        if guard is not None and label and getattr(guard, "require_confirmation", True):
            prompt = guard.stage_from_tool(label)
            if prompt:
                return prompt

        try:
            if command == "shutdown":
                a.system.system.shutdown(60)
                return "Shutting down in 60 seconds. Say 'cancel shutdown' to stop."
            elif command == "restart":
                a.system.system.restart(60)
                return "Restarting in 60 seconds. Say 'cancel shutdown' to stop."
            elif command == "lock":
                a.system.system.lock_screen()
                return "Screen locked"
            elif command == "sleep":
                a.system.system.sleep()
                return "Going to sleep"
            elif command == "screenshot":
                a.system.keyboard.screenshot()
                return "Screenshot tool opened"
            elif command == "empty_recycle":
                a.system.system.empty_recycle_bin()
                return "Recycle bin emptied"
            return f"System command '{command}' executed."
        except Exception as e:
            return f"Could not execute command: {e}"

    def _execute_joke(self) -> str:
        """Tell a joke"""
        a = self._assistant
        if a and a.utilities:
            try:
                return a.utilities.fun.get_joke()
            except Exception:
                pass

        # Fallback jokes if utility service unavailable
        import random
        jokes = [
            "Why don't scientists trust atoms? Because they make up everything!",
            "Why did the scarecrow win an award? Because he was outstanding in his field!",
            "What do you call a fake noodle? An impasta!",
            "Why don't eggs tell jokes? They'd crack each other up!",
            "What did the janitor say when he jumped out of the closet? Supplies!",
        ]
        return random.choice(jokes)

    def _execute_weather(self, city: str = "auto") -> str:
        """Get weather information"""
        a = self._assistant
        if not a or not a.utilities:
            return "Weather service not available."

        try:
            data = a.utilities.weather.get_weather(city)
            return a.utilities.weather.format_weather(data)
        except Exception as e:
            return f"Could not get weather: {e}"

    def shutdown(self):
        """Clean up resources"""
        self._initialized = False
        self.client = None
        self._clients = []
        self._cooldown_until = []
        self.conversation_history = []