import re
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django_recaptcha.fields import ReCaptchaField
from django_recaptcha.widgets import ReCaptchaV2Checkbox


def normalizar_rut(valor: str) -> str:
    return re.sub(r"[^0-9kK]", "", valor or "").upper()


def validar_y_normalizar_rut(valor: str) -> str:
    rut_limpio = normalizar_rut(valor)

    if not re.match(r"^\d{7,8}[0-9K]$", rut_limpio):
        raise forms.ValidationError("El formato del RUT es inválido.")

    cuerpo = rut_limpio[:-1]
    dv_ingresado = rut_limpio[-1]

    suma = 0
    multiplo = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplo
        multiplo = multiplo + 1 if multiplo < 7 else 2

    resto = 11 - (suma % 11)
    if resto == 11:
        dv_calculado = "0"
    elif resto == 10:
        dv_calculado = "K"
    else:
        dv_calculado = str(resto)

    if dv_ingresado != dv_calculado:
        raise forms.ValidationError(
            "El RUT ingresado no es válido (dígito verificador incorrecto)."
        )

    return rut_limpio


class LoginClienteForm(AuthenticationForm):
    def clean_username(self):
        username = self.cleaned_data.get("username")
        if username:
            return normalizar_rut(username)
        return username


class RegistroClienteForm(UserCreationForm):
    username = forms.CharField(
        max_length=12,
        required=True,
        label="RUT",
        help_text="Ejemplo: 12345678-9 o 12.345.678-9",
    )
    first_name = forms.CharField(max_length=30, required=True, label="Nombre")
    last_name = forms.CharField(max_length=30, required=True, label="Apellido")
    email = forms.EmailField(required=True, label="Correo Electrónico")

    captcha = ReCaptchaField(
        widget=ReCaptchaV2Checkbox(),
        label="",
        error_messages={"required": "Por favor, confirma que eres humano."},
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != "captcha":
                clases_actuales = field.widget.attrs.get("class", "")
                field.widget.attrs["class"] = f"{clases_actuales} form-control".strip()

    def clean_username(self):
        rut = self.cleaned_data.get("username")
        rut_limpio = validar_y_normalizar_rut(rut)

        if User.objects.filter(username__iexact=rut_limpio).exists():
            raise forms.ValidationError(
                "Este RUT ya se encuentra registrado en nuestro sistema. Intenta iniciar sesión."
            )

        return rut_limpio