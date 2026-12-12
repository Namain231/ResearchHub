from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET"])
def root(_request):
    return Response(
        {
            "service": "researchhub",
            "docs": "/api/docs/",
            "health": "/api/health/",
        }
    )


urlpatterns = [
    path("", root),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/health/", include("apps.common.health_urls")),
    path("api/settings/", include("apps.common.setting_urls")),
    path("api/documents/", include("apps.documents.urls")),
    path("api/conversations/", include("apps.conversations.urls")),
    path("api/chat/", include("apps.retrieval.urls")),
]
