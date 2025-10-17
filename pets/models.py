from django.db import models

# Create your models here.
from django.conf import settings

User = settings.AUTH_USER_MODEL

class Pet(models.Model):
    SPECIES_CHOICES = [
        ('dog', 'Perro'),
        ('cat', 'Gato'),
        ('other', 'Otro'),
    ]
    SEX_CHOICES = [('M','Macho'),('F','Hembra'),('U','Desconocido')]

    name = models.CharField(max_length=120)
    species = models.CharField(max_length=20, choices=SPECIES_CHOICES, default='dog')
    breed = models.CharField(max_length=120, blank=True)
    sex = models.CharField(max_length=1, choices=SEX_CHOICES, default='U')
    birth_date = models.DateField(null=True, blank=True)
    color = models.CharField(max_length=80, blank=True)
    microchip = models.CharField(max_length=80, blank=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_pets')  # responsable
    # Si ya tienes una app families con FamilyGroup, referencia por string:
    groups = models.ManyToManyField('families.FamilyGroup', through='PetGroup', blank=True, related_name='pets')

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

class PetGroup(models.Model):
    pet = models.ForeignKey(Pet, on_delete=models.CASCADE)
    group = models.ForeignKey('families.FamilyGroup', on_delete=models.CASCADE)
    added_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('pet','group')]

class Medication(models.Model):
    name = models.CharField(max_length=150, unique=True)
    presentation = models.CharField(max_length=150, blank=True)  # ej. "Tabletas 50mg"
    notes = models.TextField(blank=True)

    def __str__(self):
        return self.name

class Treatment(models.Model):
    STATUS = [('active','Activo'), ('paused','Pausado'), ('done','Finalizado')]
    pet = models.ForeignKey(Pet, on_delete=models.CASCADE, related_name='treatments')
    diagnosis = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default='active')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_treatments')
    created_at = models.DateTimeField(auto_now_add=True)

    medications = models.ManyToManyField(Medication, through='TreatmentMedication', related_name='treatments')

    class Meta:
        ordering = ['-start_date','-id']

    def __str__(self):
        return f'{self.pet.name} - {self.diagnosis or "Tratamiento"}'

class TreatmentMedication(models.Model):
    treatment = models.ForeignKey(Treatment, on_delete=models.CASCADE, related_name='treatment_meds')
    medication = models.ForeignKey(Medication, on_delete=models.CASCADE)
    dose = models.CharField(max_length=100)          # ej. "50 mg"
    route = models.CharField(max_length=50, blank=True)  # ej. "VO", "IM", "IV"
    frequency = models.CharField(max_length=100)     # ej. "cada 12 h"
    duration_days = models.PositiveIntegerField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = [('treatment','medication','dose','frequency')]

    def __str__(self):
        return f'{self.medication.name} ({self.dose}, {self.frequency})'

class Appointment(models.Model):
    STATUS = [('scheduled','Programada'), ('done','Realizada'), ('missed','No asistió'), ('cancelled','Cancelada')]
    pet = models.ForeignKey(Pet, on_delete=models.CASCADE, related_name='appointments')
    reason = models.CharField(max_length=200)
    datetime = models.DateTimeField()
    place = models.CharField(max_length=200, blank=True)  # clínica/veterinario
    status = models.CharField(max_length=10, choices=STATUS, default='scheduled')
    related_treatment = models.ForeignKey(Treatment, null=True, blank=True, on_delete=models.SET_NULL, related_name='appointments')
    attended_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='attended_appointments')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-datetime']

    def __str__(self):
        return f'Cita {self.pet.name} - {self.datetime:%Y-%m-%d %H:%M}'

def treatment_upload_to(instance, filename):
    return f'pets/{instance.treatment.pet_id}/treatments/{instance.treatment_id}/{filename}'

class Attachment(models.Model):
    treatment = models.ForeignKey(Treatment, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to=treatment_upload_to)  # imágenes/jpg, pdf, docx, etc.
    description = models.CharField(max_length=255, blank=True)
    uploaded_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.description or self.file.name
