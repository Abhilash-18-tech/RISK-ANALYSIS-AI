"""Explicit, user-safe errors raised while reading uploaded documents."""


class DocumentIngestionError(ValueError):
    """Base class for expected input and extraction failures."""


class UnsupportedDocumentTypeError(DocumentIngestionError):
    """Raised when a file extension is not supported."""


class EmptyDocumentError(DocumentIngestionError):
    """Raised when a file has no usable text."""


class DocumentExtractionError(DocumentIngestionError):
    """Raised when a supported file is malformed or cannot be decoded."""
