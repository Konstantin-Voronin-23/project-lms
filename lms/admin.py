from django.contrib import admin
from .models import Course, Module, Lesson, Material, Enrollment, Subscription


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'owner', 'price', 'created_at']
    list_filter = ['created_at', 'owner']
    search_fields = ['title', 'description']


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'order']
    list_filter = ['course']
    ordering = ['course', 'order']


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ['title', 'get_course', 'module', 'owner', 'created_at']
    list_filter = ['module__course', 'owner']
    search_fields = ['title', 'description']

    def get_course(self, obj):
        return obj.module.course.title if obj.module and obj.module.course else "-"

    get_course.short_description = 'Курс'


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ['title', 'lesson', 'material_type', 'order']
    list_filter = ['material_type', 'lesson']
    ordering = ['lesson', 'order']


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'status', 'progress', 'enrolled_at']
    list_filter = ['status', 'course']
    search_fields = ['user__username', 'course__title']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'created_at']
    list_filter = ['course']
    search_fields = ['user__username', 'course__title']
