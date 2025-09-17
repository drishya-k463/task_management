from django.urls import path
from . import views
from .views import get_tasks, update_task, get_task_report

urlpatterns = [
    path("hello/", views.my_api_view, name="hello_api"),

    path("", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("superadmin/dashboard/", views.superadmin_dashboard, name="superadmin_dashboard"),
    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
    path("user/dashboard/", views.user_dashboard, name="user_dashboard"),

    path("superadmin/users/", views.manage_users, name="manage_users"),
    path("superadmin/users/delete/<int:user_id>/", views.delete_user, name="delete_user"),

    path("tasks/", views.manage_tasks, name="manage_tasks"),
    path("tasks/<int:task_id>/status/<str:status>/", views.change_task_status, name="change_task_status"),
    path("tasks/<int:task_id>/reports/", views.task_reports, name="task_reports"),

    path("tasks", get_tasks, name="get_tasks"),
    path("tasks/<int:task_id>", update_task, name="update_task"),
    path("tasks/<int:task_id>/report", get_task_report, name="get_task_report"),

    path("reports/submit/", views.submit_report, name="submit_report"),
]


