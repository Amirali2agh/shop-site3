from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from .settings import BASE_DIR

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("shop.urls")),
]

if settings.DEBUG:
    # Development convenience: serve the static storefront from the same origin
    # as the cart API so cookies and CSRF work without a proxy or CORS layer.
    # Production keeps serving `public/` from Caddy (see DEPLOY.md).
    public_dir = BASE_DIR.parent / "public"
    storefront_files = re_path(
        r"^(?P<path>(?:assets/.*|shop\.js|shop\.css|brand\.css))$",
        serve,
        {"document_root": public_dir},
    )
    urlpatterns += [
        path("", serve, {"document_root": public_dir, "path": "index.html"}, name="storefront"),
        storefront_files,
    ]
