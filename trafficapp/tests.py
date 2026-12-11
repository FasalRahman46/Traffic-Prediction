from unittest.mock import patch
from django.contrib.auth.hashers import check_password, make_password
from django.test import TestCase, RequestFactory
from django.contrib.sessions.middleware import SessionMiddleware
from .forms import RegisterForm
from .models import regmodel, adminreg
from .security import authenticate_account, current_account, start_session
from .views import adminregister, adminhome, feedback_view, get_weather_data, _coordinates

class SecurityTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.password = "Example-test-only-482!"
        self.user = regmodel.objects.create(uname="tester", email="test@example.invalid", phone="1234567890", password=make_password(self.password))
        self.admin = adminreg.objects.create(uname="operator", email="admin@example.invalid", password=make_password(self.password))

    def request(self):
        request = self.factory.get("/")
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()
        return request

    def test_password_hashing(self):
        form = RegisterForm({"uname":"newuser","email":"new@example.invalid","phone":"1234567890","password":self.password})
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertNotEqual(user.password, self.password)
        self.assertTrue(check_password(self.password, user.password))

    def test_authentication(self):
        self.assertEqual(authenticate_account("user", "tester", self.password), self.user)
        self.assertIsNone(authenticate_account("user", "tester", "wrong"))
        self.assertIsNone(authenticate_account("admin", "tester", self.password))
        self.assertIsNone(authenticate_account("user", "missing", self.password))

    def test_disabled_credentials(self):
        self.user.password = make_password(None)
        self.user.save()
        self.assertIsNone(authenticate_account("user", "tester", self.password))

    def test_admin_denied_to_regular_users(self):
        request = self.request()
        start_session(request, "user", self.user)
        self.assertEqual(adminhome(request).status_code, 302)
        self.assertEqual(feedback_view(request).status_code, 302)
        self.assertEqual(adminregister(request).status_code, 403)

    def test_password_reset_invalidates_session(self):
        request = self.request()
        start_session(request, "admin", self.admin)
        self.assertEqual(current_account(request, "admin"), self.admin)
        self.admin.password = make_password("Different-test-password-9!")
        self.admin.save()
        self.assertIsNone(current_account(request, "admin"))

    @patch.dict("os.environ", {"OPENWEATHER_API_KEY": ""})
    @patch("trafficapp.views.requests.get")
    def test_missing_api_key(self, get):
        self.assertIsNone(get_weather_data("Dubai")[0])
        get.assert_not_called()

    def test_coordinates(self):
        self.assertEqual(_coordinates("25.2,55.3"), (25.2,55.3))
        for invalid in ("nan,1","91,1","1,181","bad","1,2,3"):
            with self.assertRaises(ValueError):
                _coordinates(invalid)


class ApplicationSmokeTests(TestCase):
    password = "Local-demo-test-42!"
    def setUp(self):
        self.user = regmodel.objects.create(uname="demo", email="demo@example.invalid", phone="1234567890", password=make_password(self.password))
        self.admin = adminreg.objects.create(uname="operator", email="operator@example.invalid", password=make_password(self.password))

    def sign_in(self):
        return self.client.post("/login/", {"username": self.user.uname, "password": self.password})

    def test_public_pages(self):
        for url in ("/", "/login/", "/register/", "/adlogin/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_registration_login_and_logout(self):
        response = self.client.post("/register/", {"uname": "newdemo", "email": "new@example.invalid", "phone": "1234567890", "password": self.password})
        self.assertRedirects(response, "/login/")
        self.assertTrue(check_password(self.password, regmodel.objects.get(uname="newdemo").password))
        self.assertRedirects(self.sign_in(), "/home/")
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.assertRedirects(self.client.post("/logout/"), "/")
        self.assertRedirects(self.client.get("/home/"), "/login/")

    def test_admin_dashboard(self):
        self.assertRedirects(self.client.get("/adminhome/"), "/adlogin/")
        self.assertRedirects(self.client.post("/adlogin/", {"username": self.admin.uname, "password": self.password}), "/adminhome/")
        self.assertContains(self.client.get("/adminhome/"), "Registered users")
        self.assertEqual(self.client.get("/feedbacklist/").status_code, 200)
        self.assertEqual(self.client.get("/adregister/").status_code, 403)

    def test_feedback_ownership(self):
        from .models import Feedback
        self.sign_in()
        response = self.client.post("/feedback/", {"rating": 5, "feedback_message": "Demo feedback", "user": self.admin.pk})
        self.assertRedirects(response, "/home/")
        self.assertEqual(Feedback.objects.get().user_id, self.user.pk)
        self.assertEqual(self.client.get("/feedbacklist/").status_code, 302)

    @patch.dict("os.environ", {"GOOGLE_MAPS_API_KEY": "", "OPENWEATHER_API_KEY": ""})
    @patch("trafficapp.views.requests.get")
    def test_offline_provider_failure(self, get):
        self.sign_in()
        response = self.client.post("/weather/", {"origin": "25.2,55.3", "destination": "25.3,55.4", "city": "Dubai"})
        self.assertEqual(response.status_code, 503)
        get.assert_not_called()

    @patch("trafficapp.views.get_weather_data", return_value=(30, 55, 3, "Clear"))
    @patch("trafficapp.views.get_traffic_data", return_value=(25, "Low Traffic (25.00%)"))
    def test_mocked_traffic_weather(self, traffic, weather):
        self.sign_in()
        response = self.client.post("/weather/", {"origin": "25.2,55.3", "destination": "25.3,55.4", "city": "Dubai"})
        self.assertContains(response, "Low Traffic")
        self.assertContains(response, "prediction model requires validation")

    @patch("trafficapp.views._directions", return_value={"steps": []})
    def test_mocked_route(self, directions):
        self.sign_in()
        response = self.client.post("/Traffic_Route/", {"origin": "25.2,55.3", "destination": "25.3,55.4"})
        self.assertContains(response, "leaflet")

    def test_csrf(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/login/", {"username": "demo", "password": self.password}).status_code, 403)
