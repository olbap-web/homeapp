from django.db import models

# Create your models here.




from django.db import models

from django.conf import settings


from apps.models import App
from families.models import FamilyGroup


from django.db import models

class CVProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cv_profile')
    headline = models.CharField(max_length=200, help_text="Ej: Desarrollador de Software · Python/Django")
    about_me = models.TextField(verbose_name="Perfil Profesional")
    
    # Contacto
    email = models.EmailField()
    website = models.URLField(blank=True, null=True, help_text="Tu dominio principal (ej: olbapdev.uk)")
    blog = models.URLField(blank=True, null=True, help_text="Link a tu blog o portafolio")
    linkedin = models.URLField(blank=True, null=True)
    
    # Textos extra
    cloud_devops_description = models.TextField(blank=True, null=True, help_text="Texto inferior de la tarjeta Cloud & DevOps")

    def __str__(self):
        return f"CV de {self.user.get_full_name() or self.user.username}"

class CVExperience(models.Model):
    profile = models.ForeignKey(CVProfile, on_delete=models.CASCADE, related_name='experiences')
    job_title = models.CharField(max_length=150)
    company = models.CharField(max_length=150)
    category = models.CharField(max_length=100, help_text="Ej: Informática · Desarrollador")
    
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True, help_text="Dejar en blanco si es el trabajo actual")
    is_current = models.BooleanField(default=False)
    
    time_spent = models.CharField(max_length=100, help_text="Ej: 2 años, 4 meses")
    description = models.TextField(blank=True, null=True, help_text="Párrafo introductorio (opcional)")
    
    # Usaremos un TextField donde cada línea sea un <li>
    responsibilities = models.TextField(help_text="Escribe cada responsabilidad en una línea nueva.")

    class Meta:
        ordering = ['-start_date']

class CVEducation(models.Model):
    profile = models.ForeignKey(CVProfile, on_delete=models.CASCADE, related_name='educations')
    degree = models.CharField(max_length=150)
    institution = models.CharField(max_length=150)
    order = models.IntegerField(default=1)

    class Meta:
        ordering = ['order']

class CVSkill(models.Model):
    CATEGORY_CHOICES = [
        ('TECH', 'Tecnologías'),
        ('CLOUD', 'Cloud & DevOps'),
    ]
    profile = models.ForeignKey(CVProfile, on_delete=models.CASCADE, related_name='skills')
    name = models.CharField(max_length=50)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, default='TECH')
    
    # Para darle el color oscuro (dark) o gris (secondary) según tu HTML
    is_highlighted = models.BooleanField(default=False, help_text="Marca para color oscuro (badge text-bg-dark)")
    order = models.IntegerField(default=1)

    class Meta:
        ordering = ['category', 'order']

class CVProjectHighlight(models.Model):
    profile = models.ForeignKey(CVProfile, on_delete=models.CASCADE, related_name='project_highlights')
    description = models.CharField(max_length=250, help_text="Cada punto de la sección Proyecto y Despliegue")
    order = models.IntegerField(default=1)

    class Meta:
        ordering = ['order']




class Session(models.Model):
    closed_at = models.DateTimeField(
                                    verbose_name="Fecha Término",
                                    null=True,
                                    blank=True,
                                    )
    app = models.ForeignKey(
                            App,
                            on_delete=models.PROTECT,
                            verbose_name="App Actual",
                            null=True,
                            blank=True
                            )
    user = models.ForeignKey(
                            settings.AUTH_USER_MODEL,
                            on_delete=models.PROTECT,
                            verbose_name="Usuario",
                            null=False,
                            blank=False,
                            )
    family_group = models.ForeignKey(
                            FamilyGroup,
                            on_delete=models.PROTECT,
                            verbose_name="Grupo Familiar Actual",
                            null=False,
                            blank=False,
                            )
    is_active = models.BooleanField(
                            verbose_name="Es Activa",
                            default=True,
                            null=False,
                            )
    created_at = models.DateTimeField(
                            verbose_name="Creada",
                            auto_now_add=True,
                            null=False,
                            )
    
    class Meta:
        db_table= "core_session"

    def __str__(self):

        msje = f"Sesión {self.status()} | {self.family_group} | inicio: {self.created_at.strftime("%d-%m-%Y")} "

        if self.is_active == False:
            msje = msje + f" Termino: {self.closed_at} "
        msje = msje + f" usuario: {self.user.first_name}" 
        
        if self.app:
            msje = msje+ f" app : {self.app.name}"
            
        return msje

    def status(self):
        if self.is_active and self.closed_at is None:
            return "Activa"
        return "Terminada"
    
    
    
    
    