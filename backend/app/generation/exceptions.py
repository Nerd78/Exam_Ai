"""Exceptions for question generation."""


class QuestionGenerationError(Exception):
    """Base exception for question generation failures."""
    pass


class LLMGenerationError(QuestionGenerationError):
    """LLM failed to generate valid response."""
    pass


class JSONInsertionError(QuestionGenerationError):
    """Failed to extract or parse JSON from LLM response."""
    pass


class ValidationError(QuestionGenerationError):
    """Generated question failed validation."""
    pass
