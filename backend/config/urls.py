from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.decorators.csrf import csrf_exempt
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from strawberry.django.views import GraphQLView

from comments.graphql import schema as gql_schema


class GraphQLIDEView(GraphQLView):
    graphql_ide = "graphiql"


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("comments.urls")),
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("captcha/", include("captcha.urls")),
    path("graphql/", csrf_exempt(GraphQLIDEView.as_view(schema=gql_schema.schema))),
    path("", include("django_prometheus.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
