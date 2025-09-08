import secrets, random, json
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import JsonResponse, HttpResponseBadRequest
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db import transaction
from .models import WordSearchPuzzle, WordSearchPlay, FoundWord, Difficulty
from .constants import DIFFICULTY_PRESETS, WORD_BANK_ES
from .utils.wordsearch import generate_puzzle, path_is_straight_and_contiguous, read_word_from_grid
from .utils.scoring import score_for_word

@login_required
def sopa_index(request):
    top = {}
    for k in ['easy','medium','hard']:
        qs = (WordSearchPlay.objects
              .filter(difficulty=k, finished=True)
              .select_related('user')
              .order_by('-score','seconds')[:5])
        top[k] = qs
    return render(request, 'word_search/sopa_index.html', {'top': top, 'presets': DIFFICULTY_PRESETS})

@login_required
@transaction.atomic
def sopa_new(request):
    if request.method != 'POST':
        return HttpResponseBadRequest("POST requerido")
    difficulty = request.POST.get('difficulty','easy')
    preset = DIFFICULTY_PRESETS.get(difficulty)
    if not preset:
        return HttpResponseBadRequest("Dificultad inválida")

    size = preset['size']
    words_count = preset['words_count']
    allow_diagonal = preset['allow_diagonal']
    allow_reverse = preset['allow_reverse']
    time_limit_sec = preset['time_limit_sec']

    candidates = [w for w in WORD_BANK_ES if 3 <= len(w) <= size]
    words = random.sample(candidates, min(words_count, len(candidates)))

    grid, placements = generate_puzzle(
        size=size,
        words=words,
        allow_diagonal=allow_diagonal,
        allow_reverse=allow_reverse,
        alphabet="ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"
    )

    puzzle = WordSearchPuzzle.objects.create(
        difficulty=difficulty,
        size=size,
        grid=grid,
        words=words,
        placements=placements,
        allow_diagonal=allow_diagonal,
        allow_reverse=allow_reverse,
        time_limit_sec=time_limit_sec,
        language='es',
        topic='default'
    )

    play = WordSearchPlay.objects.create(
        user=request.user,
        puzzle=puzzle,
        difficulty=difficulty,
        play_token=secrets.token_urlsafe(32)
    )

    return redirect(reverse('word_search:sopa_play', args=[play.id]))

@login_required
def sopa_play(request, play_id:int):
    play = get_object_or_404(WordSearchPlay, id=play_id, user=request.user)
    puzzle = play.puzzle
    words_left = set(puzzle.words) - set(play.found_words.values_list('word', flat=True))
    leaderboard_url = reverse('word_search:sopa_leaderboard') + f'?difficulty={play.difficulty}'
    return render(request, 'word_search/sopa_play.html', {
        'play': play,
        'puzzle': puzzle,
        'grid': puzzle.grid,
        'words': puzzle.words,
        'words_left': list(words_left),
        'preset': DIFFICULTY_PRESETS.get(play.difficulty, {}),
        'leaderboard_url': leaderboard_url,
    })

@login_required
@transaction.atomic
def sopa_found(request, play_id:int):
    if request.method != 'POST':
        return HttpResponseBadRequest("POST requerido")
    play = get_object_or_404(WordSearchPlay, id=play_id, user=request.user)
    if play.finished:
        return JsonResponse({'ok': False, 'error': 'Partida finalizada.'}, status=400)

    token = request.POST.get('play_token','')
    if token != play.play_token:
        return JsonResponse({'ok': False, 'error': 'Token inválido.'}, status=403)

    word = (request.POST.get('word','') or '').strip().upper()
    try:
        path = json.loads(request.POST.get('path','[]'))
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Path inválido.'}, status=400)

    puzzle = play.puzzle
    if word not in puzzle.words:
        return JsonResponse({'ok': False, 'error': 'Palabra no pertenece al puzzle.'}, status=400)

    if FoundWord.objects.filter(play=play, word=word).exists():
        return JsonResponse({'ok': False, 'error': 'Palabra ya marcada.'}, status=400)

    if not path or not path_is_straight_and_contiguous(path):
        return JsonResponse({'ok': False, 'error': 'Selección no contigua.'}, status=400)

    spelled = read_word_from_grid(puzzle.grid, path)
    if spelled is None:
        return JsonResponse({'ok': False, 'error': 'Selección fuera de la grilla.'}, status=400)

    if spelled != word and spelled[::-1] != word:
        return JsonResponse({'ok': False, 'error': 'Las letras no coinciden.'}, status=400)

    placement = puzzle.placements.get(word)
    if placement and (path != placement and path != list(reversed(placement))):
        return JsonResponse({'ok': False, 'error': 'Ruta no coincide con el puzzle.'}, status=400)

    mult = DIFFICULTY_PRESETS.get(play.difficulty, {}).get('mult', 1.0)
    pts = score_for_word(len(word), mult)

    FoundWord.objects.create(play=play, word=word, path=path, points=pts)
    play.found_count += 1
    play.score += pts
    play.save(update_fields=['found_count','score'])

    return JsonResponse({'ok': True, 'new_score': play.score, 'found_count': play.found_count})

@login_required
@transaction.atomic
def sopa_finish(request, play_id:int):
    if request.method != 'POST':
        return HttpResponseBadRequest("POST requerido")
    play = get_object_or_404(WordSearchPlay, id=play_id, user=request.user)
    if play.finished:
        return JsonResponse({'ok': True, 'score': play.score, 'seconds': play.seconds})

    token = request.POST.get('play_token','')
    if token != play.play_token:
        return JsonResponse({'ok': False, 'error': 'Token inválido.'}, status=403)

    try:
        seconds = int(request.POST.get('seconds','0'))
        seconds = max(0, seconds)
    except ValueError:
        seconds = 0

    play.seconds = seconds
    play.finished = True
    play.ended_at = timezone.now()
    play.save(update_fields=['seconds','finished','ended_at'])

    return JsonResponse({'ok': True, 'score': play.score, 'seconds': play.seconds})

@login_required
def sopa_leaderboard(request):
    difficulty = request.GET.get('difficulty','easy')
    qs = (WordSearchPlay.objects
          .filter(difficulty=difficulty, finished=True)
          .select_related('user')
          .order_by('-score','seconds')[:20])
    return render(request, 'word_search/sopa_leaderboard.html', {'plays': qs, 'difficulty': difficulty})
