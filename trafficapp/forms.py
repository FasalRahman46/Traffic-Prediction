# forms.py
from django import forms
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from .models import regmodel,adminreg,Feedback
from django.core.exceptions import ValidationError

class RegisterForm(forms.ModelForm):
    class Meta:
        model = regmodel
        fields = ['uname', 'email', 'phone', 'password']

    password = forms.CharField(widget=forms.PasswordInput, min_length=12, max_length=128)

    def clean_password(self):
        password = self.cleaned_data['password']
        validate_password(password)
        return password

    def save(self, commit=True):
        account = super().save(commit=False)
        account.password = make_password(self.cleaned_data['password'])
        if commit:
            account.save()
        return account
    def clean_uname(self):
        uname = self.cleaned_data.get('uname')
        if regmodel.objects.filter(uname=uname).exists():
            raise ValidationError("Username already exists.")
        return uname

class AdRegisterForm(forms.ModelForm):
    class Meta:
        model = adminreg
        fields = ['uname', 'email',  'password']

    password = forms.CharField(widget=forms.PasswordInput, min_length=12, max_length=128)

    def clean_password(self):
        password = self.cleaned_data['password']
        validate_password(password)
        return password

    def save(self, commit=True):
        account = super().save(commit=False)
        account.password = make_password(self.cleaned_data['password'])
        if commit:
            account.save()
        return account

    def clean_uname(self):
        uname = self.cleaned_data.get('uname')
        if adminreg.objects.filter(uname=uname).exists():
            raise ValidationError("Username already exists.")
        return uname


class FeedbackForm(forms.ModelForm):
    rating = forms.IntegerField(min_value=1, max_value=5)
    class Meta:
        model = Feedback
        fields = ['rating', 'feedback_message']
        widgets = {
            'feedback_message': forms.Textarea(attrs={'cols': 60, 'rows': 5}),
        }