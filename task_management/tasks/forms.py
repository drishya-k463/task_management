from django import forms
from .models import User, Task, Report

class UserForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, required=False)

    class Meta:
        model = User
        fields = ["username", "email", "role", "password", "assigned_admin"]
        widgets = {
            "role": forms.Select(),
            "assigned_admin": forms.Select()
        }


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'assigned_to', 'status']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user')  
        super().__init__(*args, **kwargs)

        if user.role == 'superadmin':
            self.fields['assigned_to'].queryset = User.objects.exclude(role='superadmin')
        elif user.role == 'admin':
            self.fields['assigned_to'].queryset = User.objects.filter(assigned_admin=user)


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ["task", "worked_hours", "details"]



