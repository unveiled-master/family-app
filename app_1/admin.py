from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(Family)
admin.site.register(Member)
admin.site.register(Relationship)
admin.site.register(SubTree)
admin.site.register(Permissions)