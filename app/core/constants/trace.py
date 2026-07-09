from enum import Enum


class TraceType(str, Enum):
    NODE = "node"
    GRAPH = "graph"


class TraceTag(str, Enum):
    AGENT = "agent"
    MEMORY = "memory"
    RAG = "rag"
    EVALUATE = "evaluate"


class LLMOps(str, Enum):
    PHOENIX = "phoenix"
    LANGFUSE = "langfuse"
    NONE = "none"
