from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
import re

from django.contrib.auth.forms import AuthenticationForm

class LoginClienteForm(AuthenticationForm):
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            # Limpiamos puntos, guiones y espacios justo antes de que Django valide
            username = username.replace('.', '').replace('-', '').replace(' ', '').upper()
        return username

class RegistroClienteForm(UserCreationForm):
    # Sobrescribimos el campo username para pedir el RUT
    username = forms.CharField(
        max_length=12, 
        required=True, 
        label="RUT", 
        help_text="Ejemplo: 12345678-9 (sin puntos y con guion)"
    )
    first_name = forms.CharField(max_length=30, required=True, label="Nombre")
    last_name = forms.CharField(max_length=30, required=True, label="Apellido")
    email = forms.EmailField(required=True, label="Correo Electrónico")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    def clean_username(self):
        rut = self.cleaned_data.get('username')
        
        # 1. Limpieza extrema
        rut_limpio = rut.replace('.', '').replace('-', '').replace(' ', '').upper()
        
        # 2. Validar formato
        import re
        if not re.match(r'^\d{7,8}[0-9K]$', rut_limpio):
            raise forms.ValidationError("RUT inválido. Revisa los números y el dígito verificador.")
            
        # 3. NUEVO: Validar si ya existe en la base de datos
        # Buscamos si hay algún usuario que ya tenga este RUT limpio
        if User.objects.filter(username=rut_limpio).exists():
            raise forms.ValidationError("Este RUT ya se encuentra registrado en nuestro sistema. Intenta iniciar sesión.")
            
        return rut_limpio