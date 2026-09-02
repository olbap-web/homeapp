from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
# 1. Importaciones del reCAPTCHA
from django_recaptcha.fields import ReCaptchaField
from django_recaptcha.widgets import ReCaptchaV2Checkbox
import re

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
        help_text="Ejemplo: 12345678-9"
    )
    first_name = forms.CharField(max_length=30, required=True, label="Nombre")
    last_name = forms.CharField(max_length=30, required=True, label="Apellido")
    email = forms.EmailField(required=True, label="Correo Electrónico")
    
    # 2. Agregamos el campo del reCAPTCHA
    captcha = ReCaptchaField(
        widget=ReCaptchaV2Checkbox(),
        label='', # Sin etiqueta para que se vea limpio
        error_messages={'required': 'Por favor, confirma que eres humano.'}
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'first_name', 'last_name', 'email'] # No es necesario incluir el captcha aquí

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 3. Iteramos asegurando que form-control NO se aplique al reCAPTCHA
        for name, field in self.fields.items():
            if name != 'captcha':
                field.widget.attrs.update({'class': 'form-control'})

    def clean_username(self):
        rut = self.cleaned_data.get('username')
        
        # 1. Limpieza extrema
        rut_limpio = rut.replace('.', '').replace('-', '').replace(' ', '').upper()
        
        # 2. Validar formato básico
        if not re.match(r'^\d{7,8}[0-9K]$', rut_limpio):
            raise forms.ValidationError("El formato del RUT es inválido.")
            
        # 3. Validar matemáticamente el Dígito Verificador (Módulo 11)
        cuerpo = rut_limpio[:-1]
        dv_ingresado = rut_limpio[-1]
        
        suma = 0
        multiplo = 2
        
        # Recorremos el cuerpo de atrás hacia adelante
        for c in reversed(cuerpo):
            suma += int(c) * multiplo
            multiplo += 1
            if multiplo == 8:
                multiplo = 2
                
        dv_esperado = 11 - (suma % 11)
        
        if dv_esperado == 11:
            dv_calculado = '0'
        elif dv_esperado == 10:
            dv_calculado = 'K'
        else:
            dv_calculado = str(dv_esperado)
            
        if dv_ingresado != dv_calculado:
            raise forms.ValidationError("El RUT ingresado no es válido (Dígito verificador incorrecto).")
            
        # 4. Validar si ya existe en la base de datos
        if User.objects.filter(username=rut_limpio).exists():
            raise forms.ValidationError("Este RUT ya se encuentra registrado en nuestro sistema. Intenta iniciar sesión.")
            
        return rut_limpio