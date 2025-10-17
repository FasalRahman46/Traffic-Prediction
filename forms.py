# forms.py
from django import forms
from .models import regmodel,adminreg,Feedback
from django.core.exceptions import ValidationError

class RegisterForm(forms.ModelForm):
    class Meta:
        model = regmodel
        fields = ['uname', 'email', 'phone', 'password']

    password = forms.CharField(widget=forms.PasswordInput)
    def clean_uname(self):
        uname = self.cleaned_data.get('uname')
        if regmodel.objects.filter(uname=uname).exists():
            raise ValidationError("Username already exists.")
        return uname

class AdRegisterForm(forms.ModelForm):
    class Meta:
        model = adminreg
        fields = ['uname', 'email',  'password']

    password = forms.CharField(widget=forms.PasswordInput)

    def clean_uname(self):
        uname = self.cleaned_data.get('uname')
        if adminreg.objects.filter(uname=uname).exists():
            raise ValidationError("Username already exists.")
        return uname


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['rating', 'feedback_message']
        widgets = {
            'feedback_message': forms.Textarea(attrs={'cols': 60, 'rows': 5}),
        }