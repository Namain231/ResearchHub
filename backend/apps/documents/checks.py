from django.conf import settings
from django.core.checks import Error, register


@register()
def check_embedding_dimension(app_configs, **kwargs):
    if settings.EMBEDDING_DIMENSION != 384:
        return [
            Error(
                "EMBEDDING_DIMENSION must be 384 to match the pgvector column.",
                hint="The default model, all-MiniLM-L6-v2, outputs 384 values. Another width needs a migration.",
                id="documents.E001",
            )
        ]
    return []
