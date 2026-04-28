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
def services(request):
    return render(request,"services.html")

# courses
def courses(request):
    if request.method == "GET":
        print(request.GET)
        course_data=Course.objects.all()
        print(course_data)
        live_data=LiveSession.objects.all()
        print(course_data)
        # fetch modul from course
        
        # fetch resource from lesson
        # resource_data=Resource.objects.filter(lesson=lesson_data)
        # print(resource_data)

        return render(request,"courses.html",{"course_data":course_data,"live_data":live_data})
    elif request.method == "POST":
        type = request.POST.get('type')
        course_id = request.POST.get('course_id')
        live_sessions_id = request.POST.get('live_sessions_id')
        if type == 'c':
            # courses = Course.objects.filter(id=course_id).first()
            selected_course = Course.objects.filter(id=course_id).first()
            # The[] QuerySet value for an exact lookup must be limited to one result using slicing.
            data=dict()
            # module=Module.objects.filter(course=selected_course)
            # for module_data in module:
            #     lesson_data=Lesson.objects.filter(module=module_data)
            #     data[module_data.title]={"module":module_data,"lesson":lesson_data}
            # print(data)
            modules = Module.objects.filter(course=selected_course).prefetch_related('lessons')
                
                
        elif type == 'l':

            # courses = Course.objects.filter(id=course_id).first()
            selected_course = LiveSession.objects.filter(id=live_sessions_id).first()
            module_data=None
            lesson_data=None

        return render(request, 'detailedview.html', {'course_data': courses,'selected_course': selected_course,'type':type,'modules':modules})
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