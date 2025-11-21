from django.urls import include, path
from rest_framework.routers import DefaultRouter

from testing.apps import TestingConfig

app_name = TestingConfig.name

router = DefaultRouter()

urlpatterns = [
    path("", include(router.urls)),
]

urlpatterns += router.urls