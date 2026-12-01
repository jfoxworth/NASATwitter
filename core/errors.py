"""Errors that callers are expected to handle."""


class PostError(Exception):
    """Base class: the message is safe to show to the owner."""


class SourceError(PostError):
    """A source or its content could not be used."""


class GenerationError(PostError):
    """The model did not produce a usable post."""
