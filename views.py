from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
import pandas as pd
import numpy as np
import joblib
import requests
from .forms import *
from .models import *
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.db.models import Avg, Count

import requests
import folium
import polyline
def index(request):
    return render(request,'index.html')

##################admin

def adminregister(request):
    if request.method == 'POST':
        form = AdRegisterForm(request.POST)
        if form.is_valid():
            form.save()  # Save the new user data in the database
            return redirect(adminlogin)  # Redirect to login page after successful registration
        else:
            return render(request, 'adminre.html', {'form': form})
    else:
        form = AdRegisterForm()

    return render(request, 'adminre.html', {'form': form})

def adminlogin(request):
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['password']

        # Check if the user exists with the given username and password
        try:
            user = adminreg.objects.filter(uname=username, password=password).first()
            # If the user is found, log them in by setting a session variable
            request.session['user_id'] = user.id  # Store user ID in session
            return redirect(adminhome)  # Redirect to a dashboard or homepage
        except adminreg.DoesNotExist:
            # If user is not found or credentials don't match
            messages.error(request, "Invalid username or password.")
            return redirect(adminlogin)  # Stay on the login page
    return render(request, 'adminlog.html')

def adminhome(request):
    total_users = regmodel.objects.count()
    total_feedback = Feedback.objects.count()
    feedback = Feedback.objects.all()
    average_rating = Feedback.objects.aggregate(Avg('rating'))['rating__avg'] or 0

    # Pass data to template
    context = {
        'total_users': total_users,
        'total_feedback': total_feedback,
        'average_rating': average_rating,
        "feedback":feedback
    }

    return render(request, 'adminhome.html', context)


########################################

def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()  # Save the new user data in the database
            return redirect(login)  # Redirect to login page after successful registration
        else:
            return render(request, 'register.html', {'form': form})
    else:
        form = RegisterForm()

    return render(request, 'register.html', {'form': form})

def login(request):
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['password']

        # Check if the user exists with the given username and password
        try:
            user = regmodel.objects.filter(uname=username, password=password).first()
            # If the user is found, log them in by setting a session variable
            request.session['user_id'] = user.id  # Store user ID in session
            request.session['username'] = user.uname
            return redirect(home)  # Redirect to a dashboard or homepage
        except regmodel.DoesNotExist:
            # If user is not found or credentials don't match
            messages.error(request, "Invalid username or password.")
            return redirect(login)  # Stay on the login page
    return render(request, 'login.html')

def home(request):
    # Retrieve the user_id and username from the session
    user_id = request.session.get('user_id', None)  # Default to None if no user_id is found
    username = request.session.get('username', None)  # Default to None if no username is found

    return render(request, 'home.html', {'user_id': user_id, 'username': username})



scaler = joblib.load(r"C:\Users\user1\PycharmProjects\datascience\traffic\trafficapp\scaler.pkl")
rf_model = joblib.load(r"C:\Users\user1\Downloads\Traffic Accident Prediction\accident_model.pkl")


# API KEYS (Replace with your own)
GOOGLE_MAPS_API_KEY = "AIzaSyDA_4_kSBRLdVeV1CcFJ3Ef9PTX7YGpf2s"
OPENWEATHER_API_KEY = "65393df4cb36b210d203d2356df08069"
city = "kochi"


def get_traffic_data(origin, destination):
    """Fetch real-time traffic data from Google Maps API."""
    TRAFFIC_URL = f"https://maps.googleapis.com/maps/api/directions/json?origin={origin}&destination={destination}&departure_time=now&key={GOOGLE_MAPS_API_KEY}"

    response = requests.get(TRAFFIC_URL)
    traffic_data = response.json()

    if traffic_data["status"] == "OK":
        legs = traffic_data["routes"][0]["legs"][0]
        normal_duration = legs["duration"]["value"]
        traffic_duration = legs["duration_in_traffic"]["value"]

        # Calculate Traffic Congestion Percentage
        traffic_percentage = ((traffic_duration - normal_duration) / normal_duration) * 100

        # 🚦 Fix Negative Traffic Percentage
        traffic_percentage = max(0, traffic_percentage)

        # Assign Traffic Level
        if traffic_percentage <= 30:
            traffic_status = f"🟢 Low Traffic ({traffic_percentage:.2f}%)"
        elif traffic_percentage <= 60:
            traffic_status = f"🟡 Moderate Traffic ({traffic_percentage:.2f}%)"
        else:
            traffic_status = f"🔴 High Traffic ({traffic_percentage:.2f}%)"

        return traffic_percentage, traffic_status
    else:
        return None, None


def get_weather_data(city):
    """Fetch real-time weather data from OpenWeather API."""
    WEATHER_URL = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"

    response = requests.get(WEATHER_URL)
    weather_data = response.json()

    if "main" in weather_data:
        temperature = weather_data["main"]["temp"]
        humidity = weather_data["main"]["humidity"]
        wind_speed = weather_data["wind"]["speed"]
        weather_condition = weather_data["weather"][0]["main"]

        return temperature, humidity, wind_speed, weather_condition
    else:
        return None, None, None, "Error fetching weather data"


def predict_accident_risk(traffic_percentage, temperature, humidity, wind_speed):
    """Predict accident risk using the trained ML model."""

    input_data = pd.DataFrame([{
        "Index": 1,
        "Latitude": 9.9312,
        "Light_Conditions": 1,
        "District Area": 5,
        "Longitude": 76.2673,
        "Number_of_Casualties": 2,
        "Number_of_Vehicles": 3,
        "Road_Surface_Conditions": 1,
        "Road_Type": 2,
        "Urban_or_Rural_Area": 1,
        "Weather_Conditions": 1,
        "Vehicle_Type": 3
    }])

    # Scale input data
    scaled_data = scaler.transform(input_data)

    # Predict accident risk probability
    accident_risk = rf_model.predict_proba(scaled_data)[0][1] * 100  # Convert to percentage

    return accident_risk
def weather_predict(request):
    if request.method=="POST":

# 🛣️ Input: Origin and Destination
#         origin = "9.957759,76.308655"  # Vytilla
#         destination = "10.026693,76.308326"  # edappally
        origin=request.POST.get("origin")
        destination=request.POST.get("destination")
        city=request.POST.get("city")
        # 🔍 Step 1: Fetch Traffic Data
        traffic_percentage, traffic_status = get_traffic_data(origin, destination)

        # 🔍 Step 2: Fetch Weather Data
        temperature, humidity, wind_speed, weather_condition = get_weather_data(city)

        if traffic_percentage is not None and temperature is not None:
            # 🔍 Step 3: Predict Accident Risk
            accident_risk = predict_accident_risk(traffic_percentage, temperature, humidity, wind_speed)

            # ✅ Final Output
            print(f"📍 Origin: {origin}")
            print(f"📍 Destination: {destination}")
            print(f"🚦 Traffic: {traffic_status}")
            print(f"🌡️ Temperature: {temperature}°C")
            print(f"💧 Humidity: {humidity}%")
            print(f"💨 Wind Speed: {wind_speed} m/s")
            print(f"🚧 Predicted Accident Risk: {accident_risk:.2f}%")
            context = {
                'origin': origin,
                'destination': destination,
                'traffic_status': traffic_status,
                'temperature': temperature,
                'humidity': humidity,
                'wind_speed': wind_speed,
                'accident_risk': accident_risk,
            }
            return render(request,'weatherdisp.html',context)
            # return HttpResponse(f"📍 Origin: {origin} 📍 Destination: {destination} 🚦 Traffic: {traffic_status} 🌡️ Temperature: {temperature}°C")
        else:
            print("⚠️ Error fetching traffic or weather data.")
            return HttpResponse("⚠️ Error fetching traffic or weather data.")
    # return render(request,"traffic_predict.html")


###################################################traffic rooute

def Traffic_Route(request):
    if request.method == "POST":
        # 🛣️ Input: Origin and Destination
        #         origin = "9.957759,76.308655"  # Vytilla
        #         destination = "10.026693,76.308326"  # edappally
        origin = request.POST.get("origin")
        destination = request.POST.get("destination")
        traffic_map = plot_route_on_map(request,origin, destination)
        traffic_map
        return render(request, "traffic_route.html")
    return render(request,"traffic_predict.html")


GOOGLE_MAPS_API_KEY = "AIzaSyDA_4_kSBRLdVeV1CcFJ3Ef9PTX7YGpf2s"


def get_route_with_traffic(origin, destination):
    """Fetch route data including traffic conditions from Google Maps API."""
    url = f"https://maps.googleapis.com/maps/api/directions/json?origin={origin}&destination={destination}&departure_time=now&traffic_model=best_guess&key={GOOGLE_MAPS_API_KEY}"

    response = requests.get(url)
    route_data = response.json()

    if route_data["status"] == "OK":
        return route_data["routes"][0]["legs"][0]["steps"]
    else:
        print("⚠️ Error: No route found.")
        return None


def get_traffic_color(traffic_duration, normal_duration):
    """Assigns traffic colors based on congestion level."""
    if normal_duration == 0 or traffic_duration is None:
        return "gray"  # No Data

    traffic_delay = traffic_duration - normal_duration
    congestion_percentage = (traffic_delay / normal_duration) * 100

    if congestion_percentage > 50:
        return "red"  # Heavy Traffic
    elif 25 < congestion_percentage <= 50:
        return "orange"  # Moderate Traffic
    elif 10 < congestion_percentage <= 25:
        return "yellow"  # Light Traffic
    else:
        return "green"  # Free Flow


def plot_route_on_map(request,origin, destination):
    """Plots the route with traffic colors on an interactive map and saves as HTML."""
    # Convert lat/lon strings to float
    origin_lat, origin_lon = map(float, origin.split(","))
    dest_lat, dest_lon = map(float, destination.split(","))

    # Create a map centered between origin and destination
    traffic_map = folium.Map(location=[(origin_lat + dest_lat) / 2, (origin_lon + dest_lon) / 2], zoom_start=10)

    # Fetch Route Data
    route_steps = get_route_with_traffic(origin, destination)

    if not route_steps:
        return None

    # Add Origin and Destination Markers
    folium.Marker([origin_lat, origin_lon], tooltip="Origin", icon=folium.Icon(color="blue")).add_to(traffic_map)
    folium.Marker([dest_lat, dest_lon], tooltip="Destination", icon=folium.Icon(color="red")).add_to(traffic_map)

    # Plot route with traffic colors
    for step in route_steps:
        polyline_points = polyline.decode(step["polyline"]["points"])

        normal_duration = step["duration"]["value"]  # Normal travel time
        traffic_duration = step.get("duration_in_traffic", {}).get("value", normal_duration)  # Actual travel time

        traffic_color = get_traffic_color(traffic_duration, normal_duration)

        folium.PolyLine(polyline_points, color=traffic_color, weight=6, opacity=0.7).add_to(traffic_map)

    # Save Map as HTML
    map_file = r"C:\Users\user1\PycharmProjects\datascience\traffic\trafficapp\templates/traffic_route.html"
    traffic_map.save(map_file)

    print(f"✅ Traffic Map Saved: {map_file}")

    return traffic_map


# @login_required
def feedback(request):
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            # Fetch the user from the session (assuming you store user info in session)
            user_id = request.session.get('user_id')
            user = regmodel.objects.get(id=user_id)  # Get the user from the adminreg model

            # Save the feedback with the current user
            feedback = form.save(commit=False)
            feedback.user = user  # Assign the user from session
            feedback.save()  # Save the feedback to the database

            # Success message and redirect
            messages.success(request, "Feedback submitted successfully!")
            return redirect(home)  # Redirect after successful submission
    else:
        form = FeedbackForm()

    return render(request, 'feedback.html', {'form': form})

def feedback_view(request):
    # Fetch all feedback objects
    feedback_list = Feedback.objects.all()

    # Pass the feedback objects to the template
    return render(request, 'feedback_list.html', {'feedback_list': feedback_list})