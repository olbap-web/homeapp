from django.db import models
from django.contrib.auth.models import User

class Difficulty(models.TextChoices):
    EASY = 'easy', 'Fácil'
    MEDIUM = 'medium', 'Media'
    HARD = 'hard', 'Difícil'
    CUSTOM = 'custom', 'Personalizada'

class WordSearchPuzzle(models.Model):
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices)
    size = models.PositiveIntegerField(default=12)
    alphabet = models.CharField(max_length=64, default='ABCDEFGHIJKLMNÑOPQRSTUVWXYZ')
    grid = models.JSONField()        # lista de strings (cada string = fila)
    words = models.JSONField()       # lista de palabras en MAYÚSCULAS
    placements = models.JSONField()  # dict { "WORD":[[r,c],...], ... }
    allow_diagonal = models.BooleanField(default=True)
    allow_reverse = models.BooleanField(default=True)
    time_limit_sec = models.PositiveIntegerField(default=600)
    language = models.CharField(max_length=8, default='es')
    topic = models.CharField(max_length=64, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Sopa {self.size}x{self.size} - {self.difficulty} ({self.id})"

class WordSearchPlay(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    puzzle = models.ForeignKey(WordSearchPuzzle, on_delete=models.CASCADE)
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices)
    score = models.IntegerField(default=0)
    found_count = models.PositiveIntegerField(default=0)
    seconds = models.PositiveIntegerField(default=0)
    finished = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    play_token = models.CharField(max_length=64, unique=True)
    hints_used = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Play #{self.id} - {self.user} - {self.difficulty}"

class FoundWord(models.Model):
    play = models.ForeignKey(WordSearchPlay, on_delete=models.CASCADE, related_name='found_words')
    word = models.CharField(max_length=64)
    path = models.JSONField()          # [(r,c), ...]
    points = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('play', 'word')

    def __str__(self):
        return f"{self.word} (+{self.points})"
