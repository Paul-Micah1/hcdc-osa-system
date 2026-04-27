from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from .models import Company, Department, CustomUser
from .forms import AdminRegisterForm, RegisterForm


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        messages.error(request, 'Invalid credentials')
    return render(request, 'login.html')


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created. You can now log in.')
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                messages.error(request, f"{field}: {', '.join(errors)}")
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})


def forgot_password(request):
    return render(request, 'forgotpassword.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    companies = Company.objects.select_related('department').all()
    departments = Department.objects.all()
    return render(request, 'dashboard.html', {'companies': companies, 'departments': departments})


@login_required
def department_detail(request, dept_id):
    department = get_object_or_404(Department, pk=dept_id)
    companies = Company.objects.filter(department=department)
    return render(request, 'department_detail.html', {'department': department, 'companies': companies})


@login_required
def department_add_edit(request, dept_id=None):
    if request.method == 'POST':
        name = request.POST.get('name')
        if dept_id:
            dept = get_object_or_404(Department, pk=dept_id)
            dept.name = name
            dept.save()
            return redirect('department_detail', dept_id=dept.id)
        else:
            dept = Department.objects.create(name=name)
            return redirect('department_detail', dept_id=dept.id)
    context = {}
    if dept_id:
        context['department'] = get_object_or_404(Department, pk=dept_id)
    return render(request, 'department.html', context)


@login_required
def management_panel(request):
    companies = Company.objects.select_related('department').all()
    departments = Department.objects.all()
    statuses = ['Active', 'Terminated', 'For Renewal', 'Non-Renewal']
    action = 'Add'
    company = None
    
    # If editing a company, get it from query parameter
    company_id = request.GET.get('company')
    if company_id:
        company = get_object_or_404(Company, pk=company_id)
        action = 'Edit'
    
    # Handle POST (form submission)
    if request.method == 'POST':
        company_name = request.POST.get('business_name')
        dept_id = request.POST.get('department')
        address = request.POST.get('address')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        status = request.POST.get('status')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        logo = request.FILES.get('logo')
        
        if company_id:
            # Update existing
            company.name = company_name
            company.address = address
            company.email = email
            company.phone = phone
            company.status = status
            company.start_date = start_date if start_date else None
            company.end_date = end_date if end_date else None
            if logo:
                company.logo = logo
            company.save()
        else:
            # Create new
            company = Company.objects.create(
                name=company_name,
                department_id=dept_id,
                address=address,
                email=email,
                phone=phone,
                status=status,
                start_date=start_date if start_date else None,
                end_date=end_date if end_date else None,
                logo=logo
            )
        
        messages.success(request, f'Company {action.lower()}ed successfully')
        # Redirect to the company detail page
        return redirect('company_detail', company_id=company.id)
    
    context = {
        'companies': companies,
        'departments': departments,
        'statuses': statuses,
        'company': company,
        'action': action
    }
    return render(request, 'partnership-management-panel.html', context)


@login_required
def company_detail(request, company_id):
    company = get_object_or_404(Company, pk=company_id)
    return render(request, 'company_detail.html', {'company': company})


@login_required
def company_delete(request, company_id):
    company = get_object_or_404(Company, pk=company_id)
    company.delete()
    return redirect('management_panel')


@login_required
def profile_page(request):
    user = request.user
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        avatar = request.FILES.get('avatar')

        if first_name is not None:
            user.first_name = first_name
        if last_name is not None:
            user.last_name = last_name
        if email:
            user.email = email
        if phone is not None:
            user.phone = phone
        if avatar:
            user.avatar = avatar
        user.save()
        messages.success(request, 'Profile updated')
        return redirect('profile_page')

    return render(request, 'profile.html', {'user': user})


def admin_register(request):
    if request.method == 'POST':
        form = AdminRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            dept_id = request.POST.get('department')
            if dept_id:
                try:
                    user.department = Department.objects.get(pk=int(dept_id))
                except Exception:
                    pass
            user.save()
            messages.success(request, 'Admin registered. Awaiting superadmin approval.')
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                messages.error(request, f"{field}: {', '.join(errors)}")
    else:
        form = AdminRegisterForm()
    departments = Department.objects.all()
    return render(request, 'admin_register.html', {'form': form, 'departments': departments})


@login_required
def pending_admins(request):
    # Show all inactive admins (pending approval)
    pending_admins = CustomUser.objects.filter(role='admin', is_active=False)
    return render(request, 'pending_admins.html', {'pending_admins': pending_admins})


@login_required
def approve_admin(request, admin_id):
    admin = get_object_or_404(CustomUser, pk=admin_id)
    admin.is_active = True
    admin.save()
    return redirect('admin_approval_list')


@login_required
def reject_admin(request, admin_id):
    admin = get_object_or_404(CustomUser, pk=admin_id)
    admin.delete()
    return redirect('admin_approval_list')
