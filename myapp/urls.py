from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),  # Combined student/admin login
    path('register/', views.register, name='register'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('logout', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('department/<int:dept_id>/', views.department_detail, name='department_detail'),
    path('department/add/', views.department_add_edit, name='department_add'),
    path('department/edit/<int:dept_id>/', views.department_add_edit, name='department_edit'),
    path('company/', views.management_panel, name='management_panel'),
    path('company/<int:company_id>/', views.company_detail, name='company_detail'),
    path('company/delete/<int:company_id>/', views.company_delete, name='company_delete'),
    path('profile/', views.profile_page, name='profile_page'),
    path('admin-register/', views.admin_register, name='admin_register'),
    path('admin-approvals/', views.pending_admins, name='admin_approval_list'),
    path('admin-approve/<int:admin_id>/', views.approve_admin, name='approve_admin'),
    path('admin-reject/<int:admin_id>/', views.reject_admin, name='reject_admin'),
]
