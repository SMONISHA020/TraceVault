from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('accounts.urls')),
    path('api/', include('cases.urls')),
    path('api/', include('evidence.urls')),
    path('api/', include('timeline.urls')),
    path('api/', include('audit.urls')),
    path('api/', include('reports.urls')),
]
