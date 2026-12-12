class ResearchHubError(Exception):
    """Error whose message is safe to show in the UI."""


class PDFValidationError(ResearchHubError):
    pass


class PDFExtractionError(ResearchHubError):
    pass


class DuplicateDocumentError(ResearchHubError):
    def __init__(self, existing_id: str, filename: str) -> None:
        self.existing_id = existing_id
        self.filename = filename
        super().__init__("This PDF was already uploaded.")


class EmbeddingError(ResearchHubError):
    pass


class EmbeddingDimensionError(EmbeddingError):
    pass


class RetrievalError(ResearchHubError):
    pass


class LLMError(ResearchHubError):
    pass


class UnsafePathError(ResearchHubError):
    pass


class IngestionSuperseded(Exception):
    """A newer ingestion run replaced this one. Do not mark the document failed."""


class SettingsValidationError(ResearchHubError):
    def __init__(self, errors: dict[str, str]) -> None:
        self.errors = errors
        super().__init__("Some settings are invalid.")
