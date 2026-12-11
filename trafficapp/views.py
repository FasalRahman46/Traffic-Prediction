import os
import math
import requests
import folium
import polyline

from django.contrib import messages
from django.db.models import Avg
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .forms import RegisterForm, FeedbackForm
from .models import regmodel, Feedback
from .security import authenticate_account, start_session, require_role

def index(request):
    return render(request, "index.html")

def adminregister(request):
    return HttpResponseForbidden("Administrator accounts must be provisioned by an authorized operator.")

def _login(request, role, template, destination):
    if request.method == "POST":
        account = authenticate_account(role, request.POST.get("username", ""), request.POST.get("password", ""))
        if account is not None:
            start_session(request, role, account)
            return redirect(destination)
        messages.error(request, "Invalid username or password.")
    return render(request, template)

def adminlogin(request):
    return _login(request, "admin", "adminlog.html", "/adminhome/")

@require_role("admin")
def adminhome(request):
    return render(request, "adminhome.html", {
        "total_users": regmodel.objects.count(),
        "total_feedback": Feedback.objects.count(),
        "feedback": Feedback.objects.all(),
        "average_rating": Feedback.objects.aggregate(Avg("rating"))["rating__avg"] or 0,
    })

def register(request):
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("/login/")
    return render(request, "register.html", {"form": form})

def login(request):
    return _login(request, "user", "login.html", "/home/")

@require_POST
def logout(request):
    request.session.flush()
    return redirect("/")

@require_role("user")
def home(request):
    return render(request, "home.html", {"user_id": request.traffic_account.pk, "username": request.traffic_account.uname})

def _provider_json(url, params, key_name, key_param):
    key = os.environ.get(key_name)
    if not key:
        return None
    try:
        response = requests.get(url, params={**params, key_param: key}, timeout=(3, 10))
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        # Do not log provider URLs or exception messages containing credentials.
        return None

def _directions(origin, destination):
    data = _provider_json("https://maps.googleapis.com/maps/api/directions/json",
        {"origin": origin, "destination": destination, "departure_time": "now", "traffic_model": "best_guess"},
        "GOOGLE_MAPS_API_KEY", "key")
    try:
        if data and data["status"] == "OK":
            return data["routes"][0]["legs"][0]
    except (KeyError, TypeError, IndexError):
        pass
    return None

def get_traffic_data(origin, destination):
    leg = _directions(origin, destination)
    try:
        normal = leg["duration"]["value"]
        actual = leg["duration_in_traffic"]["value"]
        if normal <= 0:
            return None, None
        percentage = max(0, (actual - normal) / normal * 100)
        status = "Low" if percentage <= 30 else "Moderate" if percentage <= 60 else "High"
        return percentage, f"{status} Traffic ({percentage:.2f}%)"
    except (KeyError, TypeError, ValueError):
        return None, None

def get_weather_data(city):
    data = _provider_json("https://api.openweathermap.org/data/2.5/weather",
        {"q": city, "units": "metric"}, "OPENWEATHER_API_KEY", "appid")
    try:
        return data["main"]["temp"], data["main"]["humidity"], data["wind"]["speed"], data["weather"][0]["main"]
    except (KeyError, TypeError, IndexError):
        return None, None, None, "Weather unavailable"

def _coordinates(value):
    if not isinstance(value, str) or len(value) > 100:
        raise ValueError("Invalid coordinates")
    lat, lon = map(float, value.split(","))
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid coordinates")
    return lat, lon

@require_role("user")
@require_POST
def weather_predict(request):
    origin = request.POST.get("origin", "")
    destination = request.POST.get("destination", "")
    city = request.POST.get("city", "").strip()
    try:
        _coordinates(origin)
        _coordinates(destination)
    except ValueError:
        return HttpResponse("Enter valid latitude, longitude pairs.", status=400)
    if not city or len(city) > 100:
        return HttpResponse("Enter a valid city.", status=400)
    percentage, status = get_traffic_data(origin, destination)
    temperature, humidity, wind_speed, condition = get_weather_data(city)
    if percentage is None or temperature is None:
        return HttpResponse("Traffic or weather service unavailable.", status=503)
    # The original model ignored all live inputs and its artifact is missing.
    # Do not display a misleading risk percentage until a validated model exists.
    return render(request, "weatherdisp.html", {"origin": origin, "destination": destination,
        "traffic_status": status, "temperature": temperature, "humidity": humidity,
        "wind_speed": wind_speed, "weather_condition": condition})

def get_traffic_color(traffic_duration, normal_duration):
    if not normal_duration or traffic_duration is None:
        return "gray"
    congestion = (traffic_duration - normal_duration) / normal_duration * 100
    return "red" if congestion > 50 else "orange" if congestion > 25 else "yellow" if congestion > 10 else "green"

@require_role("user")
def Traffic_Route(request):
    if request.method != "POST":
        return render(request, "traffic_predict.html")
    origin = request.POST.get("origin", "")
    destination = request.POST.get("destination", "")
    try:
        start, end = _coordinates(origin), _coordinates(destination)
    except ValueError:
        return HttpResponse("Enter valid latitude, longitude pairs.", status=400)
    leg = _directions(origin, destination)
    if not leg:
        return HttpResponse("Route service unavailable.", status=503)
    try:
        route = folium.Map(location=[(start[0] + end[0]) / 2, (start[1] + end[1]) / 2], zoom_start=10)
        folium.Marker(start, tooltip="Origin").add_to(route)
        folium.Marker(end, tooltip="Destination").add_to(route)
        for step in leg["steps"]:
            normal = step["duration"]["value"]
            actual = step.get("duration_in_traffic", {}).get("value")
            folium.PolyLine(polyline.decode(step["polyline"]["points"]),
                color=get_traffic_color(actual, normal), weight=6, opacity=.7).add_to(route)
        return HttpResponse(route.get_root().render())
    except (KeyError, TypeError, ValueError, IndexError):
        return HttpResponse("Route data unavailable.", status=503)

@require_role("user")
def feedback(request):
    form = FeedbackForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        entry = form.save(commit=False)
        entry.user = request.traffic_account
        entry.save()
        messages.success(request, "Feedback submitted successfully.")
        return redirect("/home/")
    return render(request, "feedback.html", {"form": form})

@require_role("admin")
def feedback_view(request):
    return render(request, "feedback_list.html", {"feedback_list": Feedback.objects.all()})
