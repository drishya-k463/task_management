from django.shortcuts import render
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import User, Task, Report
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from .forms import UserForm, TaskForm, ReportForm
from django.urls import reverse
import jwt
from datetime import datetime, timedelta
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json
from .jwt_auth import get_jwt_user
from django.contrib.auth.hashers import make_password



def my_api_view(request):
    data = {"message": "Hello, JSON!"}
    return JsonResponse(data)



def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
        if user:
            auth_login(request, user) 

            if user.role == "user":
                return redirect("user_dashboard")
            elif user.role == "admin":
                return redirect("admin_dashboard")
            elif user.role == "superadmin":
                return redirect("superadmin_dashboard")
        else:
            return render(request, "login.html", {"error": "Invalid credentials"})
    return render(request, "login.html")


@csrf_exempt
@require_http_methods(["GET"])
def get_tasks(request):
    payload, error = get_jwt_user(request)
    if error:  
        return error
    if payload["role"] != "user":
        return JsonResponse({"error": "Only users can view their tasks"}, status=403)

    tasks = Task.objects.filter(assigned_to_id=payload["user_id"]).values(
        "id", "title", "description", "status"
    )
    return JsonResponse({"tasks": list(tasks)}, safe=False)


@csrf_exempt
@require_http_methods(["PUT"])
def update_task(request, task_id):
    payload, error = get_jwt_user(request)
    if error:
        return error

    if payload["role"] != "user":
        return JsonResponse({"error": "Only users can update tasks"}, status=403)

    try:
        task = Task.objects.get(id=task_id, assigned_to_id=payload["user_id"])
    except Task.DoesNotExist:
        return JsonResponse({"error": "Task not found"}, status=404)

    data = json.loads(request.body.decode("utf-8"))
    status = data.get("status")
    report = data.get("report")
    worked_hours = data.get("worked_hours")

    if status == "Completed":
        if not report or not worked_hours:
            return JsonResponse(
                {"error": "Completion report and worked hours required"},
                status=400,
            )
        task.status = "Completed"
        task.completion_report = report
        task.worked_hours = worked_hours
        task.save()
    else:
        task.status = status
        task.save()

    return JsonResponse({"message": "Task updated successfully"})


@csrf_exempt
@require_http_methods(["GET"])
def get_task_report(request, task_id):
    payload, error = get_jwt_user(request)
    if error:
        return error

    if payload["role"] not in ["admin", "superadmin"]:
        return JsonResponse({"error": "Permission denied"}, status=403)

    try:
        task = Task.objects.get(id=task_id, status="Completed")
    except Task.DoesNotExist:
        return JsonResponse({"error": "Completed task not found"}, status=404)

    return JsonResponse({
        "id": task.id,
        "title": task.title,
        "completion_report": task.completion_report,
        "worked_hours": task.worked_hours,
    })


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required(login_url='/')
def superadmin_dashboard(request):
    user = request.user
    if user.role != "superadmin":
        return redirect("login")  


    from .models import User, Task
    users = User.objects.all()
    tasks = Task.objects.all()

    context = {
        "users": users,
        "tasks": tasks,
    }
    return render(request, "dashboard_superadmin.html", context)


@login_required(login_url='/')  
def admin_dashboard(request):
    user = request.user

    if user.role != "admin":
        if user.role == "superadmin":
            return redirect("superadmin_dashboard")
        else:
            return redirect("user_dashboard")

    users = User.objects.filter(assigned_admin=user)

    tasks = Task.objects.filter(assigned_by=user)

    reports = Report.objects.filter(task__assigned_by=user)

    context = {
        "users": users,
        "tasks": tasks,
        "reports": reports
    }
    return render(request, "dashboard_admin.html", context)


@login_required
def user_dashboard(request):
    if request.user.role != "user":
        return redirect("login")
    
    tasks = Task.objects.filter(assigned_to=request.user).select_related("assigned_by")
    reports = Report.objects.filter(submitted_by=request.user)
    
    return render(request, "dashboard_user.html", {"tasks": tasks, "reports": reports})


def manage_users(request):
    users = User.objects.exclude(role="superadmin")
    admins = User.objects.filter(role="admin")

    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        role = request.POST.get("role")
        assigned_admin_id = request.POST.get("assigned_admin")
        assigned_admin = User.objects.filter(id=assigned_admin_id).first() if assigned_admin_id else None


        if username and role:
            user = User.objects.create(
                username=username,
                email=email,
                role=role,
                password=make_password(password) if password else make_password("default123")
            )
            if assigned_admin:
                user.assigned_admin = assigned_admin
                user.save()
            return redirect("manage_users")

    return render(request, "manage_users.html", {"users": users, "admins": admins})

def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.delete()
    return redirect("manage_users")


def create_task(request):
    users = User.objects.filter(role="user")
    if request.method == "POST":
        title = request.POST.get("title")
        description = request.POST.get("description")
        assigned_to_id = request.POST.get("assigned_to")
        assigned_user = User.objects.get(id=assigned_to_id)
        Task.objects.create(title=title, description=description, assigned_to=assigned_user, assigned_by=request.user)
        return redirect('tasks') 
    return render(request, "create_task.html", {"users": users})


def manage_tasks(request):
    users = User.objects.filter(role='user')
    tasks = Task.objects.all().select_related('assigned_to', 'assigned_by')

    if request.method == "POST":
        title = request.POST.get("title")
        description = request.POST.get("description")
        assigned_to_id = request.POST.get("assigned_to")
        status = request.POST.get("status", "Pending")

        assigned_user = User.objects.get(id=assigned_to_id)
        Task.objects.create(
            title=title,
            description=description,
            assigned_to=assigned_user,
            assigned_by=request.user,
            status=status
        )
        return redirect('manage_tasks')

    return render(request, "manage_tasks.html", {"users": users, "tasks": tasks})


@login_required
def change_task_status(request, task_id, status):
    if request.user.role not in ["admin", "superadmin"]:
        return redirect("login")
    task = get_object_or_404(Task, id=task_id)
    
    if request.user.role == "admin" and task.assigned_by != request.user:
        return redirect("manage_tasks")
    task.status = status
    task.save()
    return redirect("manage_tasks")

@login_required
def submit_report(request):
    if request.user.role != "user":
        return redirect("login")
    if request.method == "POST":
        form = ReportForm(request.POST)
        if form.is_valid():
            r = form.save(commit=False)
            r.submitted_by = request.user
            r.save()
            return redirect("user_dashboard")
    else:
        
        form = ReportForm()
        form.fields['task'].queryset = Task.objects.filter(assigned_to=request.user)
    return render(request, "submit_report.html", {"form": form})



def task_reports(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if request.user.role == "superadmin" or \
       (request.user.role == "admin" and task.assigned_by == request.user) or \
       (request.user.role == "user" and task.assigned_to == request.user):
        reports = task.reports.select_related("submitted_by").all()
        return render(request, "task_reports.html", {"task": task, "reports": reports})
    return redirect("login")

