from django.urls import path
from login.api import views

urlpatterns = [
  path('sign-up/<str:link>/<str:token>', views.sign_up,),
  path('admin-login', views.admin_login),
  path('create-family', views.create_family),
  path('log-out', views.log_out),
  path('admin-login', views.sign_up),
  path('set-password/<str:member_id>', views.set_password),
]
