from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
import os
from django.db.models import Sum
from decimal import Decimal
import uuid

def get_notes_upload_path(instance, filename):
    return os.path.join('static', 'notes', timezone.now().strftime('%Y/%m/%d'), filename)

def get_course_trailer_upload_path(instance, filename):
    return os.path.join('static', 'course_trailer', timezone.now().strftime('%Y/%m/%d'), filename)

def get_course_video_upload_path(instance, filename):
    return os.path.join('static', 'course_video', timezone.now().strftime('%Y/%m/%d'), filename)

class User(AbstractUser):
    SUBSCRIPTION_CHOICES = [
        ('none', 'No Subscription'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly'),
    ]

    school_at = models.CharField(max_length=255, blank=True, null=True)
    working_at = models.CharField(max_length=255, blank=True, null=True)
    mobile_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    is_teacher = models.BooleanField(default=False)
    profile_pic = models.ImageField(upload_to='static/profile_pics/', default='default.jpg')
    subscription_status = models.CharField(max_length=20, choices=SUBSCRIPTION_CHOICES, default='none')
    subscription_expiry = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.username})"

class Course(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    # New Field: Stores a list of learning objectives
    # Example: ["Advanced SQL", "Production-ready Orchestration"]
    skills = models.JSONField(default=list, help_text="Enter a list of skill the student will learn")
    learning_outcomes = models.JSONField(default=list, help_text="Enter a list of what the student will learn")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    original_price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0) # e.g., 10.00 for 10%
    is_sale_active = models.BooleanField(default=False)
    sale_end_date = models.DateTimeField(null=True, blank=True)
    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='authored_courses')
    thumbnail = models.ImageField(upload_to='static/course_thumbnails/')
    trailer = models.FileField(upload_to=get_course_trailer_upload_path)
    notes_pdf = models.FileField(upload_to=get_notes_upload_path)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_free = models.BooleanField(default=False)
    
    def __str__(self):
        return self.title
    def save(self, *args, **kwargs):
        """
        Cleanup logic: If sale is inactive, force percentage to 0 
        and clear the end date.
        """
        if not self.is_sale_active:
            self.discount_percentage = Decimal('0.00')
            self.sale_end_date = None
        super().save(*args, **kwargs)

    @property
    def current_price(self):
        """
        Logic to calculate price based on sale status and expiration date.
        """
        # Auto-expire sale if the date has passed
        sale_is_valid = self.is_sale_active
        if self.is_sale_active and self.sale_end_date:
            if timezone.now() > self.sale_end_date:
                sale_is_valid = False

        if sale_is_valid and self.discount_percentage > 0:
            discount_amount = self.discount_percentage* self.original_price//100
            return self.original_price - discount_amount-1
        
        return self.original_price
    
    @property
    def sales_end_in(self):
        """
        Returns countdown only if the sale is ending within the next hour.
        Otherwise, returns an empty string.
        """
        if not self.is_sale_active or not self.sale_end_date:
            return ""

        now = timezone.now()
        time_diff = self.sale_end_date - now
        total_seconds = time_diff.total_seconds()

        # Logic: Only show if within the last hour (3600 seconds) 
        # but still in the future (> 0)
        if 0 < total_seconds <= 3600:
            minutes = int(total_seconds // 60)
            seconds = int(total_seconds % 60)
            
            # Using 02d to keep it clean (e.g., 05:09 remaining)
            return f"{minutes:02d} min {seconds:02d} sec remaining to end sale !!!"

        return ""


class Module(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0) # Controls display sequence

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.course.title} - {self.title}"

    @property
    def total_duration(self):
        """Returns the sum of all lesson durations in seconds."""
        return self.lessons.aggregate(total=Sum('duration_seconds'))['total'] or 0

    def total_duration_display(self):
        """Optional: Returns a human-readable string (MM:SS)"""
        minutes, seconds = divmod(self.total_duration, 60)
        return f"{minutes}m {seconds}s"

class Lesson(models.Model):
    CONTENT_TYPES = (
        ('video', 'Video'),
        ('article', 'Article'),
        ('quiz', 'Quiz'),
    )
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=255)
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPES)
    thumbnail = models.ImageField(upload_to='static/course_thumbnails/')
    video= models.FileField(upload_to=get_course_video_upload_path)
    body_text = models.TextField(blank=True) # For article-based lessons
    duration_seconds = models.PositiveIntegerField(default=0)
    order = models.PositiveIntegerField(default=0)
    is_preview = models.BooleanField(default=False) # If True, student can see it before buying

    class Meta:
        ordering = ['order']

class Resource(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='resources')
    file = models.FileField(upload_to='lesson_resources/')
    title = models.CharField(max_length=255) # e.g., "Cheat Sheet PDF"
    
    def __str__(self):
        return self.title



# --- LIVE SESSIONS ---
class LiveSession(models.Model):
    instructor = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    skills = models.JSONField(default=list, help_text="Enter a list of skill the student will learn")
    learning_outcomes = models.JSONField(default=list, help_text="Enter a list of what the student will learn")
    scheduled_at = models.DateTimeField()
    seats_available = models.PositiveIntegerField(default=50)
    is_free = models.BooleanField(default=False)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    thumbnail = models.ImageField(upload_to='static/course_thumbnails/')
    notes_pdf = models.FileField(upload_to=get_notes_upload_path)
    # Prerequisite: Link to another course
    meeting_url = models.TextField(blank=True)
    duration = models.IntegerField(default=30)
    prerequisite_course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name='advanced_sessions')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.scheduled_at}"

# --- TRANSACTIONS & SUBSCRIPTIONS ---
class Transaction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    # Course can be null if it's a site-wide subscription purchase
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=[('Success', 'Success'), ('Failed', 'Failed')])
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.transaction_id} - {self.status}"

class SubscriptionPlan(models.Model):
    plan_name = models.CharField(max_length=50)
    plan_description = models.TextField(blank=True)
    key_feature = models.JSONField(default=list, help_text="Enter a list of key feature in the plan")
    original_price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0) # e.g., 10.00 for 10%
    is_sale_active = models.BooleanField(default=False)
    sale_end_date = models.DateTimeField(null=True, blank=True)
    duration_days = models.IntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        """
        Cleanup logic: If sale is inactive, force percentage to 0 
        and clear the end date.
        """
        if not self.is_sale_active:
            self.discount_percentage = Decimal('0.00')
            self.sale_end_date = None
        super().save(*args, **kwargs)

    @property
    def current_price(self):
        """
        Logic to calculate price based on sale status and expiration date.
        """
        # Auto-expire sale if the date has passed
        sale_is_valid = self.is_sale_active
        if self.is_sale_active and self.sale_end_date:
            if timezone.now() > self.sale_end_date:
                sale_is_valid = False

        if sale_is_valid and self.discount_percentage > 0:
            discount_amount = self.discount_percentage* self.original_price//100
            return self.original_price - discount_amount-1
        
        return self.original_price

    def __str__(self):
        return f"{self.plan_name} - Current Price: ₹{self.current_price}"

class Order(models.Model):
    """
    Initial intent to buy. Tracks what they want before payment is confirmed.
    """
    ITEM_TYPES = (
        ('COURSE', 'Individual Course'),
        ('LIVE', 'Live Session'),
        ('SUBSCRIPTION', 'Full Subscription Plan'),
    )
    
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    )

    order_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item_type = models.CharField(max_length=20, choices=ITEM_TYPES)
    
    # Generic foreign key logic or simple ID storage
    # If item_type is 'COURSE', this is the Course ID. 
    # If 'SUBSCRIPTION', this is the SubscriptionPlan ID.
    target_item_id = models.IntegerField() 
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

class UserAccess(models.Model):
    """
    The 'Permission' table. Check this to see if a user can view content.
    """
    ACCESS_TYPES = (
        ('SINGLE', 'Single Course/Session'),
        ('ALL_ACCESS', 'Full Subscription'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    access_type = models.CharField(max_length=20, choices=ACCESS_TYPES)
    
    # Nullable if access_type is 'ALL_ACCESS'
    course_id = models.IntegerField(null=True, blank=True) 
    
    starts_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True) # Null for lifetime
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "User Access Permissions"
    @staticmethod
    def has_access(user, course_id):
        """
        Static method to check if a user has access to a specific course.
        """
        if not user.is_authenticated:
            return False
            
        now = timezone.now()
        
        # 1. Check for Active All-Access Subscription
        all_access = UserAccess.objects.filter(
            user=user,
            access_type='ALL_ACCESS',
            is_active=True
        ).filter(
            models.Q(expires_at__gt=now) | models.Q(expires_at__isnull=True)
        ).exists()
        
        if all_access:
            return False

        # 2. Check for Single Course Purchase
        single_access = UserAccess.objects.filter(
            user=user,
            access_type='SINGLE',
            course_id=course_id,
            is_active=True
        ).filter(
            models.Q(expires_at__gt=now) | models.Q(expires_at__isnull=True)
        ).exists()

        return single_access