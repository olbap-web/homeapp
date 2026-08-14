from django.db import models

# Create your models here.




from django.db import models

from django.conf import settings


from apps.models import App
from families.models import FamilyGroup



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