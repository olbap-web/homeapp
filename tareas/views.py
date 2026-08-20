import calendar
from datetime import date, datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.utils import timezone
from django.utils.timezone import localtime
from django.views.decorators.http import require_POST
from .models import Tarea, ComentarioTarea


# Importa TipoTarea en tus imports
from .models import Tarea, ComentarioTarea, TipoTarea

@login_required
def vista_calendario(request, anio=None, mes=None):
    hoy = date.today()
    anio = int(anio) if anio else hoy.year
    mes = int(mes) if mes else hoy.month

    dia_str = request.GET.get('dia')
    if dia_str:
        try:
            fecha_seleccionada = datetime.strptime(dia_str, '%Y-%m-%d').date()
        except ValueError:
            fecha_seleccionada = hoy
    else:
        fecha_seleccionada = hoy if (hoy.year == anio and hoy.month == mes) else date(anio, mes, 1)

    # --- Cálculos para la vista diaria ---
    dia_anterior = fecha_seleccionada - timedelta(days=1)
    dia_siguiente = fecha_seleccionada + timedelta(days=1)
    es_hoy_seleccionado = (fecha_seleccionada == hoy)

    cal = calendar.Calendar(firstweekday=0)
    dias_mes = cal.monthdatescalendar(anio, mes)

    fecha_inicio = dias_mes[0][0]
    fecha_fin = dias_mes[-1][-1]
    
    tareas = Tarea.objects.filter(
        fecha__gte=fecha_inicio,
        fecha__lte=fecha_fin,
        asignados=request.user
    ).distinct().select_related('tipo').prefetch_related('comentarios', 'asignados', 'creador', 'completada_por')

    tareas_por_dia = {}
    for tarea in tareas:
        tareas_por_dia.setdefault(tarea.fecha, []).append(tarea)

    tareas_dia_seleccionado = tareas_por_dia.get(fecha_seleccionada, [])

    semanas_con_tareas = []
    for semana in dias_mes:
        semana_data = []
        for dia in semana:
            semana_data.append({
                'fecha': dia,
                'es_mes_actual': dia.month == mes,
                'es_hoy': dia == hoy,
                'es_seleccionado': dia == fecha_seleccionada,
                'tareas': tareas_por_dia.get(dia, [])
            })
        semanas_con_tareas.append(semana_data)

    mes_anterior = {'anio': anio - 1, 'mes': 12} if mes == 1 else {'anio': anio, 'mes': mes - 1}
    mes_siguiente = {'anio': anio + 1, 'mes': 1} if mes == 12 else {'anio': anio, 'mes': mes + 1}

    nombres_meses = [
        "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
    ]

    active_session = getattr(request, 'active_session', None)

    if active_session and active_session.family_group:
        # Filtrar usuarios activos pertenecientes al Grupo Familiar de la sesión
        todos_los_usuarios = User.objects.filter(
            is_active=True,
            memberships__group=active_session.family_group,
            memberships__is_active=True
        ).distinct()
    else:
        todos_los_usuarios = request.user
        
    tipos_tarea = TipoTarea.objects.all()

    context = {
        'anio': anio,
        'mes': mes,
        'nombre_mes': nombres_meses[mes],
        'semanas_con_tareas': semanas_con_tareas,
        'hoy': hoy,
        'fecha_seleccionada': fecha_seleccionada,
        'tareas_dia_seleccionado': tareas_dia_seleccionado,
        'mes_anterior': mes_anterior,
        'mes_siguiente': mes_siguiente,
        'dia_anterior': dia_anterior,
        'dia_siguiente': dia_siguiente,
        'es_hoy_seleccionado': es_hoy_seleccionado,
        'todos_los_usuarios': todos_los_usuarios,
        'tipos_tarea': tipos_tarea,
        'vista_activa': request.GET.get('vista', 'dia'), # <-- Por defecto carga la vista de día
    }
    return render(request, 'tareas/calendario.html', context)


@login_required
@require_POST
def crear_tarea(request):
    titulo = request.POST.get('titulo', '').strip()
    descripcion = request.POST.get('descripcion', '').strip()
    fecha_str = request.POST.get('fecha')
    tipo_id = request.POST.get('tipo')  # <--- Leer tipo
    asignados_ids = request.POST.getlist('asignados')

    if titulo and fecha_str:
        tarea = Tarea.objects.create(
            titulo=titulo,
            descripcion=descripcion,
            fecha=fecha_str,
            creador=request.user,
            tipo_id=tipo_id if tipo_id else None  # <--- Guardar tipo
        )
        if asignados_ids:
            tarea.asignados.set(asignados_ids)
        else:
            tarea.asignados.add(request.user)

    return redirect(request.META.get('HTTP_REFERER', 'calendario'))


@login_required
def detalle_tarea_api(request, tarea_id):
    # Añadido select_related('tipo')
    tarea = get_object_or_404(Tarea.objects.select_related('tipo'), id=tarea_id, asignados=request.user)
    
    comentarios_data = [
        {
            'id': c.id,
            'usuario_id': c.usuario.id,
            'usuario_nombre': c.usuario.first_name or c.usuario.username,
            'texto': c.texto,
            'creado_en': localtime(c.creado_en).strftime('%d/%m/%Y %H:%M'), # <-- CORREGIDO
            'es_propio': c.usuario == request.user
        }
        for c in tarea.comentarios.all().select_related('usuario')
    ]

    data = {
        'id': tarea.id,
        'titulo': tarea.titulo,
        'descripcion': tarea.descripcion,
        'fecha': tarea.fecha.strftime('%Y-%m-%d'),
        'fecha_formateada': tarea.fecha.strftime('%d/%m/%Y'),
        'completada': tarea.completada,
        'tipo': {
            'id': tarea.tipo.id,
            'nombre': tarea.tipo.nombre,
            'color': tarea.tipo.color
        } if tarea.tipo else None,  # <--- Datos del tipo
        'creador': tarea.creador.first_name or tarea.creador.username,
        'creador_id': tarea.creador.id,
        'completada_por': (tarea.completada_por.first_name or tarea.completada_por.username) if tarea.completada_por else None,
        # 'completada_en': tarea.completada_en.strftime('%d/%m/%Y %H:%M') if tarea.completada_en else None,
        'completada_en': localtime(tarea.completada_en).strftime('%d/%m/%Y %H:%M') if tarea.completada_en else None, # <-- CORREGIDO
        'asignados': [
            {'id': u.id, 'nombre': u.first_name or u.username} for u in tarea.asignados.all()
        ],
        'asignados_ids': list(tarea.asignados.values_list('id', flat=True)),
        'comentarios': comentarios_data,
        'es_creador_o_asignado': True
    }
    return JsonResponse(data)


@login_required
@require_POST
def editar_tarea(request, tarea_id):
    tarea = get_object_or_404(Tarea, id=tarea_id, asignados=request.user)
    
    titulo = request.POST.get('titulo', '').strip()
    descripcion = request.POST.get('descripcion', '').strip()
    fecha_str = request.POST.get('fecha')
    tipo_id = request.POST.get('tipo')  # <--- Leer tipo
    asignados_ids = request.POST.getlist('asignados')

    if titulo:
        tarea.titulo = titulo
        tarea.descripcion = descripcion
        tarea.tipo_id = tipo_id if tipo_id else None  # <--- Actualizar tipo
        if fecha_str:
            tarea.fecha = fecha_str
        if asignados_ids:
            tarea.asignados.set(asignados_ids)
        tarea.save()

    return redirect(request.META.get('HTTP_REFERER', 'calendario'))
@login_required
@require_POST
def alternar_estado_tarea(request, tarea_id):
    tarea = get_object_or_404(Tarea, id=tarea_id, asignados=request.user)
    
    tarea.completada = not tarea.completada
    if tarea.completada:
        tarea.completada_por = request.user
        tarea.completada_en = timezone.now()
    else:
        tarea.completada_por = None
        tarea.completada_en = None
    tarea.save()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'completada': tarea.completada,
            'completada_por': (tarea.completada_por.first_name or tarea.completada_por.username) if tarea.completada_por else None,
            # 'completada_en': tarea.completada_en.strftime('%d/%m/%Y %H:%M') if tarea.completada_en else None,
            'completada_en': localtime(tarea.completada_en).strftime('%d/%m/%Y %H:%M') if tarea.completada_en else None, # <-- CORREGIDO
        })

    return redirect(request.META.get('HTTP_REFERER', 'calendario'))


@login_required
@require_POST
def agregar_comentario(request, tarea_id):
    tarea = get_object_or_404(Tarea, id=tarea_id, asignados=request.user)
    texto = request.POST.get('texto', '').strip()
    
    if texto:
        comentario = ComentarioTarea.objects.create(
            tarea=tarea,
            usuario=request.user,
            texto=texto
        )
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'id': comentario.id,
                'usuario_nombre': request.user.first_name or request.user.username,
                'texto': comentario.texto,
                # 'creado_en': comentario.creado_en.strftime('%d/%m/%Y %H:%M'),
                'creado_en': localtime(comentario.creado_en).strftime('%d/%m/%Y %H:%M'), # <-- CORREGIDO
                'es_propio': True
            })

    return redirect(request.META.get('HTTP_REFERER', 'calendario'))


@login_required
@require_POST
def editar_comentario(request, comentario_id):
    comentario = get_object_or_404(ComentarioTarea, id=comentario_id, usuario=request.user)
    texto = request.POST.get('texto', '').strip()

    if texto:
        comentario.texto = texto
        comentario.save()
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'id': comentario.id,
                'texto': comentario.texto,
                # 'actualizado_en': comentario.actualizado_en.strftime('%d/%m/%Y %H:%M')
                'actualizado_en': localtime(comentario.actualizado_en).strftime('%d/%m/%Y %H:%M') # <-- CORREGIDO
            })

    return redirect(request.META.get('HTTP_REFERER', 'calendario'))


@login_required
@require_POST
def eliminar_comentario(request, comentario_id):
    comentario = get_object_or_404(ComentarioTarea, id=comentario_id, usuario=request.user)
    comentario.delete()
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'deleted'})
    return redirect(request.META.get('HTTP_REFERER', 'calendario'))
