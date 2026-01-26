from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from app_1 import views, dashboard
import chat
from login import views as login_views
from login import api 
import login

urlpatterns = [
  path('admin/', admin.site.urls),
  path('sign-up/<str:link>/<str:token>', views.sign_up, name = 'sign_up'),
  path('login/', login_views.login, name = 'login'),
  path('set-password/<str:link>/<str:token>', views.set_password, name = 'set-password'),
  
  path('admin-login', dashboard.login, name = 'admin-login'),
  
  path('', dashboard.affiliate, name = 'dashboard'),
  path('dashboard/create_sub_tree', dashboard.create_sub_tree, name = 'create_sub_tree'),
  path('dashboard/list_sub_trees', dashboard.list_sub_trees, name = 'list_sub_trees'),
  path('dashboard/manage_sub_trees', dashboard.manage_sub_trees, name = 'manage_sub_trees'),
  
  
  path('dashboard/create_member', dashboard.create_member, name = 'create_member'),
  path('dashboard/list_members', dashboard.list_members, name = 'list_members'),
  path('dashboard/manage_members', dashboard.manage_members, name = 'manage_members'),
  path('dashboard/member_detail/<str:member_id>', dashboard.member_detail, name = 'member_detail'),
  path('dashboard/membership_requests', dashboard.membership_requests, name = 'membership_requests'),
  path('dashboard/broadcast_signup', dashboard.broadcast_signup, name = 'broadcast_signup'),
  
  
  path('auth/create-family', login_views.create_family, name ='create-family'),
  path('admin-sign-up/<str:link>/<str:token>', views.admin_sign_up, name ='admin-sign-up'),
  
  
  path('dashboard/user/set_relationships', dashboard.set_relationships, name = 'set_relationships'),
  path('dashboard/manage_relationships', dashboard.manage_relationships, name = 'manage_relationships'),
  path('dashboard/my_relationships', dashboard.my_relationships, name = 'my_relationships'),
  
  path('check-email', views.check_email, name='check_email'),
  
  path('api/', include('app_1.api.urls')),
  path('chat-api/', include('chat.api.urls')),
  path('login-api/', include('login.api.urls')),
  
  path('chat/', include('chat.urls')),
  
]


urlpatterns+=static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
