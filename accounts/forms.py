
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class ClientRegistrationForm(UserCreationForm):

    email = forms.EmailField(
        label="Электронная почта",
        required=True,
    )

    class Meta:
        model = User
        fields = ("email",)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.role = User.Role.CLIENT

        if commit:
            user.save()

        return user
