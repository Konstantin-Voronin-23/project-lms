from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Payment


@admin.register(User)
class UserAdmin(BaseUserAdmin):

    list_display = ('email', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Персональная информация', {'fields': ('phone', 'city', 'avatar')}),
        ('Права доступа', {'fields': ('role', 'is_active', 'is_staff', 'is_superuser')}),
        ('Важные даты', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'role'),
        }),
    )
    search_fields = ('email',)
    ordering = ('email',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_administrator:
            return qs
        return qs.filter(role__in=[UserRoles.TEACHER, UserRoles.STUDENT])


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = ('user', 'paid_course', 'amount', 'is_paid', 'payment_date')
    list_filter = ('is_paid', 'payment_method')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_administrator:
            return qs
        return qs.filter(paid_course__owner=request.user)
