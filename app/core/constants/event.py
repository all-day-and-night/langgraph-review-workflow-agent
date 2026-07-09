from enum import Enum


class EventType(str, Enum):
    CHAT_STARTED = "chat_started"
    CHAT_ENDED = "chat_ended"
    CHAT_ERROR = "chat_error"
    CHAT_MESSAGE = "chat_message"
    CHAT_INTERRUPT = "chat_interrupt"
    CHAT_TOOL_INPUT_START = "chat_tool_input_start"
    CHAT_TOOL_INPUT_AVAILABLE = "chat_tool_input_available"
    CHAT_TOOL_OUTPUT_AVAILABLE = "chat_tool_output_available"
    DECISION_SAVED = "decision_saved"
    HITL = "hitl"


class StreamMode(str, Enum):
    MESSAGES = "messages"
    VALUES = "values"
    UPDATES = "updates"
    CUSTOM = "custom"
    DEBUG = "debug"
