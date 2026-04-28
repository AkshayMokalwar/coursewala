from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
###
from .models import Course, LiveSession, Transaction, User, SubscriptionDetail ,Module, Lesson, Resource

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    # This adds your custom fields to the User edit page
    fieldsets = UserAdmin.fieldsets + (
        ('Professional Info', {
            'fields': ('school_at', 'working_at', 'mobile_number', 'address', 'is_teacher', 'profile_pic')
        }),
        ('Subscription', {
            'fields': ('subscription_status', 'subscription_expiry')
        }),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_teacher', 'subscription_status')

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'instructor', 'price')
# 3. Subscription Admin: Track active plans
@admin.register(SubscriptionDetail)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan_type', 'start_date', 'end_date', 'is_active')
    list_filter = ('plan_type', 'start_date')
    search_fields = ('user__username',)

    def is_active(self, obj):
        from django.utils import timezone
        return obj.end_date > timezone.now()
    is_active.boolean = True  # Shows a green check/red cross icon

# 4. Live Session Admin: Track seats and prerequisites
@admin.register(LiveSession)
class LiveSessionAdmin(admin.ModelAdmin):
    list_display = ('title', 'instructor', 'scheduled_at', 'seats_available', 'is_free')
    list_filter = ('is_free', 'scheduled_at', 'instructor')
    search_fields = ('title', 'instructor__username')


# 5. Transaction Admin: Audit-friendly read-only view
@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'user', 'amount', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('transaction_id', 'user__username')
    
    # Making these read-only prevents manual price tampering in the admin panel
    readonly_fields = ('transaction_id', 'user', 'course', 'amount', 'status', 'created_at')

    def has_add_permission(self, request):
        return False # Transactions should only be created via code, not manual entry

@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('course', 'title', 'order')

@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('module', 'title', 'content_type', 'duration_seconds', 'order', 'is_preview')

@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('lesson', 'title')
