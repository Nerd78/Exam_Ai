"""Configuration for question generation."""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class GenerationConfig:
    """Configuration for question generation."""
    
    # LLM Settings
    model_name: str = os.getenv("OLLAMA_MODEL", "phi")
    temperature: float = float(os.getenv("OLLAMA_TEMPERATURE", "0.3"))  # Lower for JSON consistency
    max_retries: int = int(os.getenv("OLLAMA_MAX_RETRIES", "3"))
    
    # Generation Settings
    context_max_length: int = int(os.getenv("CONTEXT_MAX_LENGTH", "800"))  # Reduced to avoid long outputs
    
    # Default Marks
    long_answer_marks: int = 10
    short_answer_marks: int = 3
    mcq_marks: int = 1
    
    # Feature Flags
    enable_caching: bool = os.getenv("ENABLE_CACHING", "true").lower() == "true"
    enable_validation: bool = os.getenv("ENABLE_VALIDATION", "true").lower() == "true"
    
    # Retry Settings
    retry_delay: float = float(os.getenv("RETRY_DELAY", "0.5"))
    retry_backoff: float = float(os.getenv("RETRY_BACKOFF", "1.5"))


def get_config() -> GenerationConfig:
    """Get the current generation configuration."""
    return GenerationConfig()
