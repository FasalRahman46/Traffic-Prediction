from django.urls import path
from .views import *
urlpatterns=[
    path('',index),
    path('login/',login,),
    path('register/',register),
    path('home/',home),
    path('logout/',logout, name='traffic_logout'),
    path("weather/",weather_predict),
    path('Traffic_Route/',Traffic_Route),
    path('feedback/', feedback, name='feedback'),
    #####admin
    path('adlogin/',adminlogin),
    path('adregister/',adminregister),
    path('adminhome/',adminhome),
    path('feedbacklist/', feedback_view, name='feedback_list'),
]