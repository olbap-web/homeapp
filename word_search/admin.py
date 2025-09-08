from django.contrib import admin
from .models import WordSearchPuzzle, WordSearchPlay, FoundWord

@admin.register(WordSearchPuzzle)
class PuzzleAdmin(admin.ModelAdmin):
    list_display = ('id','difficulty','size','time_limit_sec','created_at')
    search_fields = ('difficulty','topic','language')

@admin.register(WordSearchPlay)
class PlayAdmin(admin.ModelAdmin):
    list_display = ('id','user','difficulty','score','found_count','finished','started_at')
    list_filter = ('difficulty','finished')

@admin.register(FoundWord)
class FoundWordAdmin(admin.ModelAdmin):
    list_display = ('id','play','word','points','created_at')
    search_fields = ('word',)
