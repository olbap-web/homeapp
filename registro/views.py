from django.shortcuts import render

# Create your views here.
import json
from django.shortcuts import render, get_object_or_404, redirect

from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required 

from .models import Registro, Parametro, Plantilla, Linea 
from .forms import PlantillaForm, RegistroForm, RegistroUpdateForm, LineaForm

# @login_required
# def tablero_registros(request):
#     # Capturamos el parámetro de la URL si existe
#     linea_id = request.GET.get('linea_id')
    
#     # Consulta base
#     registros = Registro.objects.prefetch_related('parametros__plantilla').all()
    
#     # Aplicamos el filtro si el usuario seleccionó una línea
#     if linea_id and linea_id.isdigit():
#         registros = registros.filter(linea_id=linea_id)
        
#     # Traemos las líneas activas para poblar el menú desplegable del filtro
#     lineas_activas = Linea.objects.filter(is_active=True).order_by('nombre')
    
#     return render(request, 'registro/tablero.html', {
#         'registros': registros,
#         'lineas': lineas_activas,
#         # Convertimos a entero para comparar en el template y mantener seleccionado el filtro actual
#         'linea_seleccionada': int(linea_id) if linea_id and linea_id.isdigit() else None
#     })
    
@login_required
def tablero_registros(request):
    linea_id = request.GET.get('linea_id')
    buscar_codigo = request.GET.get('buscar_codigo', '') # Capturamos lo que el usuario escribió
    
    # Consulta base
    registros = Registro.objects.prefetch_related('parametros__plantilla').all()
    
    # 1. Aplicamos el filtro por código si existe
    if buscar_codigo:
        # icontains busca coincidencias parciales ignorando mayúsculas/minúsculas
        registros = registros.filter(codigo__icontains=buscar_codigo)
        
    # 2. Aplicamos el filtro si el usuario seleccionó una línea
    if linea_id and linea_id.isdigit():
        registros = registros.filter(linea_id=linea_id)
        
    # Traemos las líneas activas para poblar el menú desplegable del filtro
    lineas_activas = Linea.objects.filter(is_active=True).order_by('nombre')
    
    return render(request, 'registro/tablero.html', {
        'registros': registros,
        'lineas': lineas_activas,
        'linea_seleccionada': int(linea_id) if linea_id and linea_id.isdigit() else None,
        'buscar_codigo': buscar_codigo, # Lo enviamos al template
    })
 
# --- NUEVO CRUD DE LÍNEAS ---
@login_required
def gestionar_lineas(request):
    if request.method == 'POST':
        form = LineaForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('registro:gestionar_lineas')
    else:
        form = LineaForm()
        
    lineas = Linea.objects.all().order_by('id')
    return render(request, 'registro/gestionar_lineas.html', {'form': form, 'lineas': lineas})

@login_required
def editar_linea(request, linea_id):
    linea = get_object_or_404(Linea, id=linea_id)
    if request.method == 'POST':
        form = LineaForm(request.POST, instance=linea)
        if form.is_valid():
            form.save()
            return redirect('registro:gestionar_lineas')
    else:
        form = LineaForm(instance=linea)
        
    return render(request, 'registro/editar_linea.html', {'form': form, 'linea': linea})   
    
    
@login_required
def editar_plantilla(request, plantilla_id):
    plantilla = get_object_or_404(Plantilla, id=plantilla_id)
    
    if request.method == 'POST':
        # Pasamos instance=plantilla para actualizar
        form = PlantillaForm(request.POST, instance=plantilla)
        if form.is_valid():
            form.save()
            return redirect('registro:gestionar_plantillas')
    else:
        # Poblamos el formulario con los datos actuales de la plantilla
        form = PlantillaForm(instance=plantilla)
        
    return render(request, 'registro/editar_plantilla.html', {
        'form': form, 
        'plantilla': plantilla
    })


@login_required
@require_POST
def actualizar_parametro(request):
    try:
        data = json.loads(request.body)
        parametro_id = data.get('parametro_id')
        nuevo_estado = data.get('nuevo_estado')
        
        # 1. Actualizamos el parámetro
        parametro = get_object_or_404(Parametro, id=parametro_id)
        parametro.estado = nuevo_estado
        parametro.save(update_fields=['estado'])
        
        # 2. Obtenemos el registro
        registro = parametro.registro
        
        # --- NUEVA LÓGICA DE AUTOMATIZACIÓN ---
        total_parametros = registro.parametros.count()
        
        # Contamos específicamente los estados clave
        parametros_sin_iniciar = registro.parametros.filter(estado="sin_iniciar").count()
        parametros_listos = registro.parametros.filter(estado="listo").count()
        
        if total_parametros > 0:
            # Escenario 1: Todos los parámetros están intactos
            if parametros_sin_iniciar == total_parametros:
                nuevo_estado_global = "sin_iniciar"
                
            # Escenario 2: Todos los parámetros están terminados
            elif parametros_listos == total_parametros:
                nuevo_estado_global = "pendiente_revision"
                
            # Escenario 3: Cualquier otra mezcla (algunos listos, uno pendiente, otro en proceso...)
            else:
                nuevo_estado_global = "en_proceso"
                
            # Solo hacemos la consulta UPDATE a la base de datos si el estado debe cambiar
            if registro.estado != nuevo_estado_global:
                registro.estado = nuevo_estado_global
                registro.save(update_fields=['estado'])
        # --------------------------------------
        
        return JsonResponse({
            'status': 'success',
            'nuevo_porcentaje': registro.porcentaje_avance,
            'nuevo_estado_registro': registro.estado,
            'texto_registro': str(registro)
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
@login_required 
def editar_registro(request, registro_id):
    # Obtenemos el registro o devolvemos 404 si no existe
    registro = get_object_or_404(Registro, id=registro_id)
    
    if request.method == 'POST':
        # Le pasamos la 'instance' para que actualice y no cree uno nuevo
        form = RegistroUpdateForm(request.POST, instance=registro)
        if form.is_valid():
            form.save()
            return redirect('registro:tablero_registros')
    else:
        # Poblamos el formulario con los datos actuales
        form = RegistroUpdateForm(instance=registro)
        
    return render(request, 'registro/editar_registro.html', {
        'form': form, 
        'registro': registro
    })    

@login_required
def gestionar_plantillas(request):
    if request.method == 'POST':
        form = PlantillaForm(request.POST)
        if form.is_valid():
            form.save()
            # Cambia 'registro' por tu app_name si es distinto
            return redirect('registro:gestionar_plantillas') 
    else:
        form = PlantillaForm()
        
    plantillas = Plantilla.objects.all().order_by('orden')
    return render(request, 'registro/gestionar_plantillas.html', {'form': form, 'plantillas': plantillas})

@login_required
def crear_registro(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            form.save() # Aquí se dispara tu señal post_save automáticamente
            return redirect('registro:tablero_registros')
    else:
        form = RegistroForm()
        
    # Traemos las plantillas activas para mostrarlas como previsualización
    plantillas_activas = Plantilla.objects.filter(is_active=True).order_by('orden')
    
    return render(request, 'registro/crear_registro.html', {
        'form': form, 
        'plantillas_activas': plantillas_activas
    })
    
    
@login_required
@require_POST
def sincronizar_parametros(request, registro_id):
    registro = get_object_or_404(Registro, id=registro_id)
    plantillas_activas = Plantilla.objects.filter(is_active=True)
    
    # Obtenemos los IDs de las plantillas que el registro YA tiene
    plantillas_existentes = registro.parametros.values_list('plantilla_id', flat=True)
    
    # Filtramos las plantillas activas excluyendo las que ya existen
    plantillas_faltantes = plantillas_activas.exclude(id__in=plantillas_existentes)
    
    if plantillas_faltantes.exists():
        # Creamos solo los parámetros que faltan
        parametros_nuevos = [
            Parametro(registro=registro, plantilla=plantilla, estado="sin_iniciar")
            for plantilla in plantillas_faltantes
        ]
        Parametro.objects.bulk_create(parametros_nuevos)
        
    # Recargamos el tablero para mostrar los nuevos selects
    return redirect('registro:tablero_registros')