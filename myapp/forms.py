from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser, Department

# ---------------- Account Forms ----------------
class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'student'  # default role
        if commit:
            user.save()
        return user


# ---------------- Admin Registration Form ----------------
class AdminRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    department = forms.ModelChoiceField(
        queryset=Department.objects.exclude(name="HCDC"),
        required=True,
        empty_label="Select Department"
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'department', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'admin'
        user.is_active = False  # pending approval
        user.is_staff = True
        if commit:
            user.save()
        return user


# ---------------- Department Form ----------------
class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Department Name'
            })
        }
