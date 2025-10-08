from django.db import models

# Create your models here.
from django.conf import settings
from django.urls import reverse

User = settings.AUTH_USER_MODEL

class Note(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notes")
    title = models.CharField(max_length=200, db_index=True)
    content = models.TextField(blank=True, default="")
    is_pinned = models.BooleanField(default=False, db_index=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_pinned", "-updated_at", "-created_at"]
        indexes = [
            models.Index(fields=["owner", "is_archived", "-updated_at"]),
            models.Index(fields=["is_pinned"]),
        ]

    def __str__(self):
        return f"{self.title}"

    def get_absolute_url(self):
        return reverse("pbl_notes:note_detail", args=[self.pk])

    # helpers
    def pin(self):
        if not self.is_pinned:
            self.is_pinned = True
            self.save(update_fields=["is_pinned", "updated_at"])

    def unpin(self):
        if self.is_pinned:
            self.is_pinned = False
            self.save(update_fields=["is_pinned", "updated_at"])

    def archive(self):
        if not self.is_archived:
            self.is_archived = True
            self.save(update_fields=["is_archived", "updated_at"])

    def unarchive(self):
        if self.is_archived:
            self.is_archived = False
            self.save(update_fields=["is_archived", "updated_at"])
