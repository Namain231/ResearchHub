from django.urls import path
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.health import check_database, dependency_report


@method_decorator(ensure_csrf_cookie, name="dispatch")
class HealthView(APIView):
    def get(self, _request):
        database = check_database()
        ok = database["ok"]
        return Response(
            {"status": "ok" if ok else "unavailable", "service": "researchhub"},
            status=200 if ok else 503,
        )


class DependenciesView(APIView):
    def get(self, _request):
        # Always 200 so the UI can show which dependency failed.
        return Response(dependency_report())


urlpatterns = [
    path("", HealthView.as_view(), name="health"),
    path("dependencies/", DependenciesView.as_view(), name="health-dependencies"),
]
