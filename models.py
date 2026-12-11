# from django.contrib.auth.models import auth
from django.db import models
from django.contrib.auth.models import User
class regmodel(models.Model):
    uname=models.CharField(max_length=20)
    email=models.EmailField()
    phone=models.CharField(max_length=10)
    password=models.CharField(max_length=128)

class adminreg(models.Model):
    uname=models.CharField(max_length=20)
    email=models.EmailField()
    password=models.CharField(max_length=128)

class Feedback(models.Model):
    user = models.ForeignKey(regmodel, on_delete=models.CASCADE)  # Link feedback to custom user model
    rating = models.IntegerField()  # Store the number of stars selected
    feedback_message = models.TextField()  # Store the feedback message
    created_at = models.DateTimeField(auto_now_add=True)  # When the feedback was submitted

    def __str__(self):
        return f"Feedback from {self.user.uname} ({self.rating} stars)"