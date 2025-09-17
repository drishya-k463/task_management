from django.contrib import admin
from .models import User, Task, Report
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        (None, {'fields': ('role', 'assigned_admin')}),
    )

admin.site.register(User, UserAdmin)
admin.site.register(Task)
admin.site.register(Report)
