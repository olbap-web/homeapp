
# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
import json
from .models import Diagrama
from .forms import DiagramaForm

# 1. READ: Listar todos los diagramas
def lista_diagramas(request):
    diagramas = Diagrama.objects.all().order_by('-updated_at')
    return render(request, 'diagramas/lista.html', {'diagramas': diagramas})

# 2. CREATE: Crear un nuevo diagrama
def crear_diagrama(request):
    if request.method == 'POST':
        form = DiagramaForm(request.POST)
        if form.is_valid():
            diagrama = form.save()
            return redirect('diagramas:editar_diagrama', pk=diagrama.pk)
    else:
        form = DiagramaForm()
    return render(request, 'diagramas/crear.html', {'form': form})

# 3. DELETE: Eliminar un diagrama
def eliminar_diagrama(request, pk):
    diagrama = get_object_or_404(Diagrama, pk=pk)
    if request.method == 'POST':
        diagrama.delete()
        return redirect('diagramas:list')
    return render(request, 'diagramas/eliminar.html', {'diagrama': diagrama})

# 4. UPDATE (Visual): Abrir el editor Drawflow
def editar_diagrama(request, pk):
    diagrama = get_object_or_404(Diagrama, pk=pk)
    return render(request, 'diagramas/editor.html', {'diagrama': diagrama})

# 5. UPDATE (API): Guardar el JSON desde el editor
def guardar_diagrama(request, pk):
    if request.method == 'POST':
        try:
            diagrama = get_object_or_404(Diagrama, pk=pk)
            data = json.loads(request.body)
            diagrama.contenido_json = data.get('contenido')
            diagrama.save()
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error'}, status=405)