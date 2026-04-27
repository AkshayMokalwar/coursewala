from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
import os

def get_notes_upload_path(instance, filename):
    return os.path.join('static', 'notes', timezone.now().strftime('%Y/%m/%d'), filename)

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
    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='authored_courses')
    thumbnail = models.ImageField(upload_to='static/course_thumbnails/')
    notes_pdf = models.FileField(upload_to=get_notes_upload_path)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_free = models.BooleanField(default=False)
    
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

class SubscriptionDetail(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    plan_type = models.CharField(max_length=20, choices=User.SUBSCRIPTION_CHOICES)
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField()
    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.user.username} - {self.plan_type}"