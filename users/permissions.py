from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from lms.models import Course, Lesson, Material
from testing.models import Test
from rest_framework import permissions
from .models import UserRoles


class RoleRequiredMixin:
    """Базовый миксин для проверки ролей"""

    allowed_roles = []

    def dispatch(self, request, *args, **kwargs):
        if not self.has_permission():
            raise PermissionDenied("У вас недостаточно прав для этого действия")
        return super().dispatch(request, *args, **kwargs)

    def has_permission(self):
        return self.request.user.role in self.allowed_roles or self.request.user.is_administrator


class AdministratorRequiredMixin(RoleRequiredMixin):
    """Только для администраторов"""

    allowed_roles = [UserRoles.ADMIN]


class TeacherRequiredMixin(RoleRequiredMixin):
    """Для преподавателей и администраторов"""

    allowed_roles = [UserRoles.ADMIN, UserRoles.TEACHER]


class StudentRequiredMixin(RoleRequiredMixin):
    """Для студентов, преподавателей и администраторов"""

    allowed_roles = [UserRoles.ADMIN, UserRoles.TEACHER, UserRoles.STUDENT]


class OwnerRequiredMixin:
    """Миксин для проверки владения объектом"""

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        if not request.user.can_edit_course(getattr(obj, 'course', obj)):
            raise PermissionDenied("Вы не являетесь владельцем этого объекта")
        return super().dispatch(request, *args, **kwargs)


class CourseAccessMixin:
    """Миксин для проверки доступа к курсу"""

    def dispatch(self, request, *args, **kwargs):
        course = self.get_course()
        if not request.user.can_view_course(course):
            raise PermissionDenied("У вас нет доступа к этому курсу")
        return super().dispatch(request, *args, **kwargs)

    def get_course(self):
        if hasattr(self, 'course'):
            return self.course
        return get_object_or_404(Course, pk=self.kwargs.get('course_id'))


class IsAdministrator(permissions.BasePermission):
    """Класс проверяет является ли пользователь администратором, проверяя его права"""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_administrator


class IsTeacher(permissions.BasePermission):
    """Класс проверяет является ли пользователь учителем, проверяя его права"""

    def has_permission(self, request, view):
        return request.user.is_authenticated and (
                request.user.is_administrator or request.user.is_teacher
        )


class IsStudent(permissions.BasePermission):
    """Класс проверяет является ли пользователь студентом, проверяя его права"""

    def has_permission(self, request, view):
        return request.user.is_authenticated and (
                request.user.is_administrator or
                request.user.is_teacher or
                request.user.is_student
        )


class IsOwnerOrAdministrator(permissions.BasePermission):
    """Класс проверяет является ли пользователь владельцем объекта или администратором,
    сравнивая его с авторизованным пользователем"""

    def has_object_permission(self, request, view, obj):
        if request.user.is_administrator:
            return True

        if hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'owner'):
            return obj.owner == request.user

        return False


class CanManageCourse(permissions.BasePermission):
    """Проверяет права пользователя на управление курсом"""

    def has_object_permission(self, request, view, obj):
        return request.user.can_edit_course(obj)


class CanViewCourse(permissions.BasePermission):
    """Проверяет права пользователя на просмотр курса"""

    def has_object_permission(self, request, view, obj):
        return request.user.can_view_course(obj)
