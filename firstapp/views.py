from django.shortcuts import render
from firstapp.models import *
# Create your views here.

# home
def home(request):
    return render(request,"index.html")

# about
def about(request):
    return render(request,"about.html")

# contact
def Dashboard(request):
    return render(request,"Dashboard.html")

# services
def subscription(request):
    if request.method == "GET":
        subscription_data=SubscriptionPlan.objects.all()
        return render(request,"subscription.html",{"subscription_data":subscription_data})
    elif request.method == "POST":
        type = request.POST.get('type')
    return render(request,"subscription.html")

def courses(request):
    if request.method == "GET":
        course_data = Course.objects.all()
        live_data = LiveSession.objects.all()
        return render(request, "courses.html", {"course_data": course_data, "live_data": live_data})
    
    elif request.method == "POST":
        course_type = request.POST.get('type')
        course_id = request.POST.get('course_id')
        live_sessions_id = request.POST.get('live_sessions_id')
        
        has_access = False
        selected_course = None
        modules = None

        if course_type == 'c':
            selected_course = Course.objects.filter(id=course_id).first()
            modules = Module.objects.filter(course=selected_course).prefetch_related('lessons')
            
            # Check permission
            has_access = UserAccess.has_access(request.user, course_id)

        elif course_type == 'l':
            selected_course = LiveSession.objects.filter(id=live_sessions_id).first()
            # For live sessions, you might want separate logic, 
            # but for now we'll treat it as False or implement similar check
            has_access = False 

        return render(request, 'detailedview.html', {
            'selected_course': selected_course,
            'type': course_type,
            'modules': modules,
            'has_access': has_access # This is the key variable for the template
        })


# # courses
# def courses(request):
#     if request.method == "GET":
#         course_data=Course.objects.all()
#         live_data=LiveSession.objects.all()
#         return render(request,"courses.html",{"course_data":course_data,"live_data":live_data})
#     elif request.method == "POST":
#         type = request.POST.get('type')
#         course_id = request.POST.get('course_id')
#         live_sessions_id = request.POST.get('live_sessions_id')
#         if type == 'c':
#             # courses = Course.objects.filter(id=course_id).first()
#             selected_course = Course.objects.filter(id=course_id).first()
#             modules = Module.objects.filter(course=selected_course).prefetch_related('lessons')
#         elif type == 'l':
#             # courses = Course.objects.filter(id=course_id).first()
#             selected_course = LiveSession.objects.filter(id=live_sessions_id).first()
#             modules = False
           
#         return render(request, 'detailedview.html', {'course_data': courses,'selected_course': selected_course,'type':type,'modules':modules})
# registration
def registration(request):
    return render(request,"registration.html")

# login
def login(request):
    return render(request,"login.html")
# detailedview
def detailedview(request):
    return render(request,"detailedview.html")

# calendar
def calendar(request):    
    return render(request,"calendar.html")