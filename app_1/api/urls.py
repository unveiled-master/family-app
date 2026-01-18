from django.urls import path
from app_1.api import views

urlpatterns = [
  path('create_sub_tree', views.create_sub_tree),
  path('approve-requests', views.approve_requests),
  path('get-members-without-subtrees', views.get_members_without_subtrees),
  path('add-members-to-subtree', views.add_members_to_subtree),
  path('set-permissions', views.set_perms),
]
