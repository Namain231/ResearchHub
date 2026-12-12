from django.urls import path

from apps.common.setting_views import SettingsView
from apps.common.health import model_catalog
from rest_framework.response import Response
from rest_framework.views import APIView


class ModelsView(APIView):
    def get(self, _request):
        return Response(model_catalog())


urlpatterns = [
    path("", SettingsView.as_view(), name="settings"),
    path("models/", ModelsView.as_view(), name="settings-models"),
]
