from django import forms
from .models import FamilyGroup, Membership

class FamilyGroupForm(forms.ModelForm):
    class Meta:
        model = FamilyGroup
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nombre del grupo"})
        }

class InviteMemberForm(forms.Form):
    username_or_email = forms.CharField(
        label="Usuario o Email",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "usuario o correo"})
    )
    role = forms.ChoiceField(
        choices=Membership.ROLE_CHOICES,
        initial="MEMBER",
        widget=forms.Select(attrs={"class": "form-select"})
    )
