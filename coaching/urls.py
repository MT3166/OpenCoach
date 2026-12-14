from django.urls import path
from opencoach.frontend import page

urlpatterns = [path(route, page) for route in (
    '', 'login/', 'invite/<str:token>/',
    'coach/', 'coach/reports/',
    'coach/lessons/', 'coach/lessons/new/', 'coach/lessons/batch/', 'coach/lessons/<int:pk>/',
    'coach/students/', 'coach/students/<int:pk>/',
    'coach/sessions/', 'coach/sessions/<int:pk>/',
    'coach/bookings/', 'coach/bookings/<int:pk>/',
    'coach/plans/', 'coach/plans/<int:pk>/',
    'student/', 'student/sessions/', 'student/bookings/',
    'student/profile/', 'student/training/', 'student/plans/<int:pk>/',
)]
