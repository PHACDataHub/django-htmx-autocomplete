"""app URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_sample_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path

from autocomplete import urls as autocomplete_urls

from sample_app import views

urlpatterns = [
    path("", views.home, name="home"),
    path("admin/", admin.site.urls),
    path("teams/<int:team_id>/edit/", views.edit_team, name="edit_team"),
    path(
        "teams/<int:team_id>/edit/with_prefix/",
        views.example_with_prefix,
        name="edit_team_w_prefix",
    ),
    path(
        "teams/<int:team_id>/edit3/",
        views.example_with_model,
        name="edit_team_w_model",
    ),
    path(
        "static_formset_example/",
        views.static_formset_example,
        name="static_formset_example",
    ),
    path(
        "dynamic_formset_example/",
        views.dynamic_formset_example,
        name="dynamic_formset_example",
    ),
    path(
        "teams/<int:team_id>/example_w_custom_html/",
        views.example_w_html,
        name="example_w_custom_html",
    ),
    path(
        "teams/<int:team_id>/example_w_input_attrs/",
        views.example_w_input_attrs,
        name="example_w_input_attrs",
    ),
    path(
        "teams/<int:team_id>/example_w_id_search/",
        views.example_w_id_search,
        name="example_w_id_search",
    ),
    path(
        "teams/<int:team_id>/example_w_placeholder/",
        views.example_w_placeholder,
        name="example_w_placeholder",
    ),
    path(
        "teams/<int:team_id>/example_w_custom_autocomplete_attr/",
        views.example_w_custom_autocomplete_attr,
        name="example_w_custom_autocomplete_attr",
    ),
    path(
        "teams/<int:team_id>/example_w_disabled/",
        views.example_w_disabled,
        name="example_w_disabled",
    ),
    path("ac/", autocomplete_urls),
    path("app/__debug__/", include("debug_toolbar.urls")),
]
