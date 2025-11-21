from django.urls import include, path
from rest_framework.routers import DefaultRouter

from lms.apps import LmsConfig

app_name = LmsConfig.name

router = DefaultRouter()

urlpatterns = [
    path("", include(router.urls)),
]

urlpatterns += router.urls