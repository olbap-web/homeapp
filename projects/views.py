from io import BytesIO
from pathlib import Path

import openpyxl
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError
from django.db.models import F, Max, Prefetch, Q
from django.db.models.functions import Coalesce
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.text import slugify
from django.views.generic import CreateView, UpdateView

from .forms import FeatureForm, ProjectChargeForm, ProjectForm
from .models import (
    Feature,
    FeatureComment,
    Project,
    ProjectCharge,
    Sprint,
    SprintTask,
    Task,
    TaskComment,
)

TEMPLATE_EXCEL_PATH = (
    Path(settings.BASE_DIR)
    / "templates"
    / "projects"
    / "1. Registro_Semanal_TI_B10.xlsx"
)


def _format_week_label(start_dt, end_dt):
    if start_dt and end_dt:
        return f"{start_dt.strftime('%d')} al {end_dt.strftime('%d %b %Y')}"
    if start_dt:
        return start_dt.strftime("%d %b %Y")
    return ""


def _hito_linked_task_formula(row_idx: int) -> str:
    return (
        f'=IF(A{row_idx}="","",IF(COUNTIFS(Tareas!$S$5:$S$36,A{row_idx},'
        f'Tareas!$D$5:$D$36,"<>")<>1,"",IFERROR(INDEX(Tareas!$D$5:$D$36,'
        f'MATCH(A{row_idx},Tareas!$S$5:$S$36,0)),"")))'
    )


def _can_modify_task(user, task, is_project_manager=False):
    """
    Solo el usuario asignado a la tarea puede modificarla.
    Si la tarea no tiene responsable asignado, se permite al jefe de proyecto.
    """
    if task.assignee_id is not None:
        return task.assignee_id == user.id
    return bool(is_project_manager)


def _hito_aporte_formula(row_idx: int) -> str:
    return (
        f'=IF(OR(A{row_idx}="",C{row_idx}="",COUNT(D{row_idx}:E{row_idx})<>2),'
        f'"",D{row_idx}*E{row_idx})'
    )


def _hito_control_formula(row_idx: int) -> str:
    return (
        f'=IF(A{row_idx}="","",IF(OR(B{row_idx}="",C{row_idx}="",'
        f'COUNT(D{row_idx}:E{row_idx})<>2),"Incompleto",IF(OR(D{row_idx}<=0,'
        f'D{row_idx}>1,E{row_idx}<0,E{row_idx}>1),"Revisar porcentaje",'
        f'IF(AND(E{row_idx}>0,OR(LEN(TRIM(G{row_idx}))=0,'
        f'G{row_idx}="Sin avance acreditado",G{row_idx}="sin avances")),'
        f'"Falta evidencia","OK"))))'
    )


def _get_active_family_group(request):
    """
    Obtiene el grupo familiar de la sesión activa (mismo patrón que FamilyGroupMixin).
    """
    active_session = getattr(request, "active_session", None)
    return active_session.family_group if active_session else None


def _get_accessible_projects_qs(request):
    """
    Proyectos accesibles para el usuario y aislados por el grupo familiar activo
    cuando exista una sesión familiar activa.
    """
    qs = Project.objects.all().distinct()

    active_family_group = _get_active_family_group(request)
    if active_family_group:
        qs = qs.filter(family_group=active_family_group)

    return qs.order_by('-created_at')


@login_required
def export_sprint_excel(request):
    projects = _get_accessible_projects_qs(request)
    project_id = request.GET.get("project_id")
    sprint_id = request.GET.get("sprint_id")

    active_project = (
        get_object_or_404(projects, id=project_id)
        if project_id
        else projects.first()
    )
    if not active_project:
        messages.warning(request, "No hay proyectos disponibles para exportar.")
        return redirect("projects:sprint_dashboard")

    sprints = active_project.sprints.all().order_by("-is_active", "-created_at")
    active_sprint = (
        sprints.filter(id=sprint_id).first() if sprint_id else sprints.first()
    )

    if active_sprint:
        sprint_tasks = list(
            active_sprint.sprint_tasks.select_related(
                "task", "task__feature", "task__assignee"
            ).prefetch_related("task__comments")
        )
        tasks_data = [st.task for st in sprint_tasks]
    else:
        tasks_data = list(
            Task.objects.filter(feature__project=active_project)
            .select_related("feature", "assignee")
            .prefetch_related("comments")
        )

    wb = openpyxl.load_workbook(TEMPLATE_EXCEL_PATH)
    ws_tareas = wb["Tareas"]
    ws_hitos = wb["Hitos ponderados"]

    # Limpiar datos previos en Hitos ponderados (filas 5 a 324) conservando fórmulas base
    for r in range(5, 325):
        ws_hitos.cell(r, 1).value = None
        ws_hitos.cell(r, 2).value = _hito_linked_task_formula(r)
        ws_hitos.cell(r, 3).value = None
        ws_hitos.cell(r, 4).value = None
        ws_hitos.cell(r, 5).value = None
        ws_hitos.cell(r, 6).value = _hito_aporte_formula(r)
        ws_hitos.cell(r, 7).value = None
        ws_hitos.cell(r, 8).value = _hito_control_formula(r)

    priority_map = {1: "Alta", 2: "Media", 3: "Baja"}
    start_row = 5
    max_template_rows = 32  # Filas 5 a 36 en 'Tareas' (T-001 a T-032)
    hito_row = 5
    max_hito_rows = 324

    for idx, task in enumerate(tasks_data[:max_template_rows]):
        row = start_row + idx
        task_ref = ws_tareas.cell(row, 19).value or f"T-{idx + 1:03d}"

        # A: Semana | B: Fecha inicio | C: Fecha fin
        week_str = ""
        if active_sprint and active_sprint.start_date and active_sprint.end_date:
            week_str = _format_week_label(active_sprint.start_date, active_sprint.end_date)
            ws_tareas.cell(row, 2).value = active_sprint.start_date
            ws_tareas.cell(row, 3).value = active_sprint.end_date
        ws_tareas.cell(row, 1).value = week_str

        # D: Tarea | E: Descripción / Alcance
        ws_tareas.cell(row, 4).value = f"[{task.feature.title}] {task.title}"
        ws_tareas.cell(row, 5).value = task.description or task.feature.description or ""

        # F: Unidad / Área responsable
        
        ws_tareas.cell(row, 6).value = f"{active_project.project_manager.first_name} {active_project.project_manager.last_name}"

        # G: Estado | H: Prioridad
        if task.is_completed:
            estado_excel = "Completada"
        elif getattr(task, "is_incomplete", False):
            estado_excel = "Reprogramada"
        else:
            estado_excel = "En curso"
        ws_tareas.cell(row, 7).value = estado_excel
        ws_tareas.cell(row, 8).value = priority_map.get(task.priority, "Media")

        # J: Fecha compromiso
        if active_sprint and active_sprint.end_date:
            ws_tareas.cell(row, 10).value = active_sprint.end_date

        if task.is_completed:
            ws_tareas.cell(row, 11).value = task.updated_at.date() if task.updated_at else None



        ### Aqui necesitamos hacer una validacion para que si no terminamos la tarea, indicar en un comentario que no se ha terminado y que se debe reprogramar para el siguiente sprint
        ### el bloqueo de por que no terminamos la tarea.
        # L: Bloqueo / Dependencia | M: Resultado esperado
        ws_tareas.cell(row, 12).value = "sin bloqueo"
        ws_tareas.cell(row, 13).value = task.feature.title

        # N: Observaciones generales de la bitácora
        all_comments = list(task.comments.filter(is_iteration=True).order_by("created_at"))
        comments_list = [
            f"{c.created_at.strftime('%d/%m')}: {c.comment}\n"
            for c in all_comments
        ]
        ws_tareas.cell(row, 14).value = (
            "".join(comments_list).strip() if comments_list else "sin observaciones"
        )

        # O: Profesional responsable
        if task.assignee:
            full_name = f"{task.assignee.first_name} {task.assignee.last_name}".strip()
            ws_tareas.cell(row, 15).value = full_name or task.assignee.username

        # Filtrar SOLO observaciones marcadas como iteración
        iterations = [c for c in all_comments if getattr(c, "is_iteration", False)]
        iter_count = len(iterations)

        if task.is_completed:
            avance_pct = 1.0
        elif iter_count > 0:
            avance_pct = round(min(iter_count * 0.25, 0.90), 2)
        else:
            avance_pct = 0.0

        # P: Criterio de medición | T: % Avance manual
        ws_tareas.cell(row, 16).value = "Unidades verificadas"
        ws_tareas.cell(row, 20).value = avance_pct

        # Q: Justificación | R: Resultado obtenido / Evidencia (solo iteraciones)
        if iterations:
            evidencia_texto = (
                f"Iteraciones ({iter_count}) — Avance Aproximado {int(avance_pct * 100)}%"
            )
            ws_tareas.cell(row, 17).value = (
                f"Avance calculado a partir de {iter_count} iteración(es) registrada(s) "
                f"en '{task.feature.title}'."
            )
        else:
            evidencia_texto = (
                f"Completada en {active_sprint.name}."
                if (task.is_completed and active_sprint)
                else ("Completada." if task.is_completed else "Sin iteraciones registradas")
            )
            ws_tareas.cell(row, 17).value = (
                f"Tarea {'completada' if task.is_completed else 'en ejecución'} "
                f"asociada a '{task.feature.title}'."
            )

        ws_tareas.cell(row, 18).value = evidencia_texto
        ws_tareas.cell(row, 19).value = f"T-{idx + 1:03d}"


        # Crear una fila en 'Hitos ponderados' por cada observación marcada como iteración
        if iterations:
            weight_per_iter = round(1.0 / iter_count, 4)
            for it_idx, it in enumerate(iterations):
                if hito_row > max_hito_rows:
                    break
                weight = (
                    round(1.0 - weight_per_iter * (iter_count - 1), 4)
                    if it_idx == iter_count - 1
                    else weight_per_iter
                )
                iter_avance = 1.0 if task.is_completed else 0.5
                ws_hitos.cell(hito_row, 1).value = task_ref
                ws_hitos.cell(hito_row, 3).value = task.description
                ws_hitos.cell(hito_row, 4).value = weight
                ws_hitos.cell(hito_row, 5).value = iter_avance
                ws_hitos.cell(hito_row, 7).value = (
                    f"{it.created_at.strftime('%d/%m/%Y')} - {it.comment}"
                )
                hito_row += 1
        elif hito_row <= max_hito_rows:
            ws_hitos.cell(hito_row, 1).value = task_ref
            ws_hitos.cell(hito_row, 3).value = task.description
            ws_hitos.cell(hito_row, 4).value = 1.0
            ws_hitos.cell(hito_row, 5).value = 1.0 if task.is_completed else 0.0
            ws_hitos.cell(hito_row, 7).value = evidencia_texto
            hito_row += 1

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    filename_parts = [slugify(active_project.title) or "proyecto"]
    if active_sprint:
        filename_parts.append(slugify(active_sprint.name) or "sprint")
    filename = f"{'_'.join(filename_parts)}_registro_semanal.xlsx"

    response = HttpResponse(
        output.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required
def sprint_dashboard(request):
    projects = _get_accessible_projects_qs(request)

    project_id = request.GET.get('project_id')
    active_project = None
    if project_id:
        active_project = get_object_or_404(projects, id=project_id)
    elif projects.exists():
        active_project = projects.first()

    is_project_manager = active_project.is_manager(request.user) if active_project else False
    team_users = active_project.get_team_users() if active_project else []

    base_url = reverse('projects:sprint_dashboard')

    def build_redirect_url(proj_id=None, spr_id=None):
        params = []
        if proj_id:
            params.append(f"project_id={proj_id}")
        if spr_id:
            params.append(f"sprint_id={spr_id}")
        return f"{base_url}?{'&'.join(params)}" if params else base_url

    if request.method == 'POST' and active_project:
        action = request.POST.get('action')

        # 1. Crear un nuevo Sprint -> SOLO el jefe de proyecto
        if action == 'create_sprint':
            if not is_project_manager:
                messages.error(request, "Solo el jefe de proyecto puede crear sprints.")
                return redirect(build_redirect_url(active_project.id))

            name = (request.POST.get('name') or '').strip()
            goal = (request.POST.get('goal') or '').strip()
            start_date = request.POST.get('start_date') or None
            end_date = request.POST.get('end_date') or None

            if not name:
                messages.warning(request, "El nombre del sprint es obligatorio.")
                return redirect(build_redirect_url(active_project.id))

            if start_date and end_date and end_date < start_date:
                messages.warning(request, "La fecha de término no puede ser anterior a la de inicio.")
                return redirect(build_redirect_url(active_project.id))

            sprint = Sprint.objects.create(
                project=active_project,
                name=name,
                goal=goal,
                start_date=start_date,
                end_date=end_date,
                is_active=True,
            )
            messages.success(request, f"Sprint '{sprint.name}' creado exitosamente.")
            return redirect(build_redirect_url(active_project.id, sprint.id))

        # 2. Crear una Tarea asociada a una Feature y vincularla opcionalmente al Sprint activo
        elif action == 'create_task':
            feature_id = request.POST.get('feature_id')
            sprint_id = request.POST.get('sprint_id') or None
            title = (request.POST.get('title') or '').strip()
            description = (request.POST.get('description') or '').strip()
            priority = int(request.POST.get('priority') or 2)
            estimated_hours = (request.POST.get('estimated_hours') or '').strip() or None
            assignee_id = request.POST.get('assignee_id') or None

            if not feature_id or not title:
                messages.warning(request, "Debes seleccionar una funcionalidad e ingresar el título de la tarea.")
                return redirect(build_redirect_url(active_project.id, sprint_id))

            feature = get_object_or_404(Feature, id=feature_id, project=active_project)

            assignee = None
            if is_project_manager and assignee_id:
                assignee = team_users.filter(id=assignee_id).first()
            elif not is_project_manager:
                assignee = request.user

            task = Task.objects.create(
                feature=feature,
                assignee=assignee,
                title=title,
                description=description,
                priority=priority,
                estimated_hours=estimated_hours,
            )

            assignee_label = (
                f"{assignee.first_name} {assignee.last_name}".strip() or assignee.username
                if assignee
                else ""
            )
            TaskComment.objects.create(
                task=task,
                author=request.user,
                comment=(
                    "Tarea creada"
                    + (f" y asignada a {assignee_label}." if assignee_label else ".")
                ),
                # is_iteration=True,
            )

            if sprint_id:
                sprint = get_object_or_404(Sprint, id=sprint_id, project=active_project)
                SprintTask.objects.get_or_create(sprint=sprint, task=task)

            messages.success(request, f"Tarea '{task.title}' creada en '{feature.title}'.")
            return redirect(build_redirect_url(active_project.id, sprint_id))

        # 3. Cambiar usuario asignado a una tarea -> SOLO el jefe de proyecto
        elif action == 'reassign_task':
            sprint_id = request.POST.get('sprint_id') or None
            if not is_project_manager:
                messages.error(request, "Solo el jefe de proyecto puede cambiar el usuario asignado a una tarea.")
                return redirect(build_redirect_url(active_project.id, sprint_id))

            task_id = request.POST.get('task_id')
            assignee_id = request.POST.get('assignee_id') or None
            task = get_object_or_404(Task, id=task_id, feature__project=active_project)

            new_assignee = None
            if assignee_id:
                new_assignee = get_object_or_404(team_users, id=assignee_id)

            old_name = (
                (task.assignee.first_name or "").strip() or task.assignee.username
                if task.assignee
                else "Sin asignar"
            )
            new_name = (
                (new_assignee.first_name or "").strip() or new_assignee.username
                if new_assignee
                else "Sin asignar"
            )

            if task.assignee_id != (new_assignee.id if new_assignee else None):
                task.assignee = new_assignee
                task.save(update_fields=['assignee', 'updated_at'])
                TaskComment.objects.create(
                    task=task,
                    author=request.user,
                    comment=f"Responsable cambiado: {old_name} → {new_name}.",
                )
                messages.success(request, f"Responsable de '{task.title}' actualizado a {new_name}.")
            else:
                messages.info(request, "La tarea ya estaba asignada a ese usuario.")

            return redirect(build_redirect_url(active_project.id, sprint_id))

        # 4. Agregar comentario a la bitácora de una tarea -> SOLO responsable de la tarea
        elif action == 'add_task_comment':
            task_id = request.POST.get('task_id')
            sprint_id = request.POST.get('sprint_id') or None
            comment_text = (request.POST.get('comment_text') or '').strip()
            is_iteration = request.POST.get('is_iteration') == '1'

            task = get_object_or_404(Task, id=task_id, feature__project=active_project)

            if not _can_modify_task(request.user, task, is_project_manager):
                messages.error(
                    request,
                    "Solo el profesional asignado a esta tarea puede registrar observaciones o iteraciones.",
                )
                return redirect(build_redirect_url(active_project.id, sprint_id))

            if comment_text:
                TaskComment.objects.create(
                    task=task,
                    author=request.user,
                    comment=comment_text,
                    is_iteration=is_iteration,
                )
                msg = (
                    "Iteración registrada en la tarea."
                    if is_iteration
                    else "Comentario agregado a la bitácora de la tarea."
                )
                messages.success(request, msg)
            else:
                messages.warning(request, "El comentario no puede estar vacío.")
            return redirect(build_redirect_url(active_project.id, sprint_id))

        # 5. Agregar una tarea existente del proyecto al Sprint
        elif action == 'assign_task':
            sprint_id = request.POST.get('sprint_id')
            task_id = request.POST.get('task_id')

            sprint = get_object_or_404(Sprint, id=sprint_id, project=active_project)
            task = get_object_or_404(Task, id=task_id, feature__project=active_project)

            try:
                SprintTask.objects.create(sprint=sprint, task=task)
                TaskComment.objects.create(
                    task=task,
                    author=request.user,
                    comment=f"Agregada al sprint '{sprint.name}'.",
                )
                messages.success(request, f"Tarea '{task.title}' agregada al sprint '{sprint.name}'.")
            except IntegrityError:
                messages.info(request, "La tarea ya se encuentra asignada a este sprint.")
            return redirect(build_redirect_url(active_project.id, sprint.id))

        # 6. Quitar una tarea del Sprint (sin eliminar la tarea base)
        elif action == 'remove_task':
            sprint_task_id = request.POST.get('sprint_task_id')
            sprint_task = get_object_or_404(
                SprintTask, id=sprint_task_id, sprint__project=active_project
            )
            sprint_id = sprint_task.sprint_id
            sprint_name = sprint_task.sprint.name
            task = sprint_task.task

            if not _can_modify_task(request.user, task, is_project_manager) and not is_project_manager:
                messages.error(request, "No tienes permisos para quitar esta tarea del sprint.")
                return redirect(build_redirect_url(active_project.id, sprint_id))

            sprint_task.delete()

            TaskComment.objects.create(
                task=task,
                author=request.user,
                comment=f"Quitada del sprint '{sprint_name}'.",
            )
            messages.info(request, "Tarea removida del sprint.")
            return redirect(build_redirect_url(active_project.id, sprint_id))

        # 7. Completar / Reabrir Tarea -> SOLO responsable de la tarea
        elif action == 'toggle_task':
            task_id = request.POST.get('task_id')
            sprint_id = request.POST.get('sprint_id') or None
            task = get_object_or_404(Task, id=task_id, feature__project=active_project)

            if not _can_modify_task(request.user, task, is_project_manager):
                messages.error(
                    request,
                    "Solo el profesional asignado a esta tarea puede cambiar su estado.",
                )
                return redirect(build_redirect_url(active_project.id, sprint_id))

            task.is_completed = not task.is_completed
            if task.is_completed:
                task.is_incomplete = False
            task.save(update_fields=['is_completed', 'is_incomplete', 'updated_at'])

            estado = "completada" if task.is_completed else "reabierta"
            TaskComment.objects.create(
                task=task,
                author=request.user,
                comment=f"Tarea marcada como {estado}.",
                is_iteration=True,
            )
            messages.info(request, f"Tarea '{task.title}' {estado}.")
            return redirect(build_redirect_url(active_project.id, sprint_id))

        # 8. Cerrar / Reabrir Sprint -> SOLO el jefe de proyecto
        elif action == 'toggle_sprint_active':
            sprint_id = request.POST.get('sprint_id')
            if not is_project_manager:
                messages.error(request, "Solo el jefe de proyecto puede cerrar o reabrir sprints.")
                return redirect(build_redirect_url(active_project.id, sprint_id))

            sprint = get_object_or_404(Sprint, id=sprint_id, project=active_project)
            sprint.is_active = not sprint.is_active
            sprint.save(update_fields=['is_active', 'updated_at'])
            estado = "activado" if sprint.is_active else "cerrado"
            messages.info(request, f"Sprint '{sprint.name}' {estado}.")
            return redirect(build_redirect_url(active_project.id, sprint.id))

        # 9. Editar Sprint (nombre, objetivo/descripción y fechas) -> SOLO jefe de proyecto y si está abierto
        elif action == 'edit_sprint':
            sprint_id = request.POST.get('sprint_id')
            if not is_project_manager:
                messages.error(request, "Solo el jefe de proyecto puede modificar sprints.")
                return redirect(build_redirect_url(active_project.id, sprint_id))

            sprint = get_object_or_404(Sprint, id=sprint_id, project=active_project)
            if not sprint.is_active:
                messages.error(
                    request,
                    "No se puede modificar un sprint cerrado. Reábrelo primero si necesitas editarlo.",
                )
                return redirect(build_redirect_url(active_project.id, sprint.id))

            name = (request.POST.get('name') or '').strip()
            goal = (request.POST.get('goal') or '').strip()
            start_date = request.POST.get('start_date') or None
            end_date = request.POST.get('end_date') or None

            if not name:
                messages.warning(request, "El nombre del sprint es obligatorio.")
                return redirect(build_redirect_url(active_project.id, sprint.id))

            if start_date and end_date and end_date < start_date:
                messages.warning(request, "La fecha de término no puede ser anterior a la de inicio.")
                return redirect(build_redirect_url(active_project.id, sprint.id))

            sprint.name = name
            sprint.goal = goal
            sprint.start_date = start_date
            sprint.end_date = end_date
            sprint.save(update_fields=['name', 'goal', 'start_date', 'end_date', 'updated_at'])

            messages.success(request, f"Sprint '{sprint.name}' actualizado.")
            return redirect(build_redirect_url(active_project.id, sprint.id))

        # 10. Editar tarea -> responsable de la tarea (y jefe de proyecto puede cambiar encargado)
        elif action == 'edit_task':
            task_id = request.POST.get('task_id')
            sprint_id = request.POST.get('sprint_id') or None
            feature_id = request.POST.get('feature_id')
            title = (request.POST.get('title') or '').strip()
            description = (request.POST.get('description') or '').strip()
            priority = int(request.POST.get('priority') or 2)
            estimated_hours_raw = (request.POST.get('estimated_hours') or '').strip()
            estimated_hours = estimated_hours_raw if estimated_hours_raw else None

            task = get_object_or_404(Task, id=task_id, feature__project=active_project)

            if not _can_modify_task(request.user, task, is_project_manager) and not is_project_manager:
                messages.error(
                    request,
                    "Solo el profesional asignado a esta tarea puede modificar su información.",
                )
                return redirect(build_redirect_url(active_project.id, sprint_id))

            new_feature = get_object_or_404(Feature, id=feature_id, project=active_project)

            if not title:
                messages.warning(request, "El título de la tarea es obligatorio.")
                return redirect(build_redirect_url(active_project.id, sprint_id))

            changes = []
            if task.feature_id != new_feature.id:
                changes.append(f"Funcionalidad: '{task.feature.title}' → '{new_feature.title}'")
            if task.title != title:
                changes.append(f"Título: '{task.title}' → '{title}'")
            if task.priority != priority:
                priority_dict = dict(Task.PRIORITY_CHOICES)
                changes.append(
                    f"Prioridad: {priority_dict.get(task.priority)} → {priority_dict.get(priority)}"
                )
            if str(task.estimated_hours or '') != str(estimated_hours or ''):
                changes.append(
                    f"Horas est.: {task.estimated_hours or '—'} → {estimated_hours or '—'}"
                )
            if (task.description or '') != description:
                changes.append("Descripción actualizada")

            if is_project_manager and 'assignee_id' in request.POST:
                assignee_id = request.POST.get('assignee_id') or None
                new_assignee = get_object_or_404(team_users, id=assignee_id) if assignee_id else None
                if task.assignee_id != (new_assignee.id if new_assignee else None):
                    old_name = (
                        (task.assignee.first_name or "").strip() or task.assignee.username
                        if task.assignee else "Sin asignar"
                    )
                    new_name = (
                        (new_assignee.first_name or "").strip() or new_assignee.username
                        if new_assignee else "Sin asignar"
                    )
                    task.assignee = new_assignee
                    changes.append(f"Encargado: {old_name} → {new_name}")

            task.feature = new_feature
            task.title = title
            task.description = description
            task.priority = priority
            task.estimated_hours = estimated_hours
            task.save(
                update_fields=[
                    'feature',
                    'assignee',
                    'title',
                    'description',
                    'priority',
                    'estimated_hours',
                    'updated_at',
                ]
            )

            if changes:
                TaskComment.objects.create(
                    task=task,
                    author=request.user,
                    comment="Tarea editada (" + "; ".join(changes) + ").",
                )

            messages.success(request, f"Tarea '{task.title}' actualizada con éxito.")
            return redirect(build_redirect_url(active_project.id, sprint_id))

        # 11. Marcar tarea como Incompleta -> SOLO responsable de la tarea
        elif action == 'mark_task_incomplete':
            task_id = request.POST.get('task_id')
            sprint_id = request.POST.get('sprint_id') or None
            task = get_object_or_404(Task, id=task_id, feature__project=active_project)

            if not _can_modify_task(request.user, task, is_project_manager):
                messages.error(
                    request,
                    "Solo el profesional asignado a esta tarea puede marcarla como incompleta.",
                )
                return redirect(build_redirect_url(active_project.id, sprint_id))

            task.is_completed = False
            task.is_incomplete = True
            task.save(update_fields=['is_completed', 'is_incomplete', 'updated_at'])

            TaskComment.objects.create(
                task=task,
                author=request.user,
                comment="Tarea marcada como incompleta / no terminada.",
                is_iteration=True,
            )
            messages.warning(request, f"Tarea '{task.title}' marcada como incompleta.")
            return redirect(build_redirect_url(active_project.id, sprint_id))

        # 12. Devolver tarea incompleta a "Por Hacer" -> SOLO responsable de la tarea
        elif action == 'restore_task_todo':
            task_id = request.POST.get('task_id')
            sprint_id = request.POST.get('sprint_id') or None
            task = get_object_or_404(Task, id=task_id, feature__project=active_project)

            if not _can_modify_task(request.user, task, is_project_manager):
                messages.error(
                    request,
                    "Solo el profesional asignado a esta tarea puede cambiar su estado.",
                )
                return redirect(build_redirect_url(active_project.id, sprint_id))

            task.is_completed = False
            task.is_incomplete = False
            task.save(update_fields=['is_completed', 'is_incomplete', 'updated_at'])

            TaskComment.objects.create(
                task=task,
                author=request.user,
                comment="Tarea devuelta al estado Por Hacer.",
            )
            messages.info(request, f"Tarea '{task.title}' devuelta a Por Hacer.")
            return redirect(build_redirect_url(active_project.id, sprint_id))

    features = []
    sprints = []
    active_sprint = None
    sprint_tasks = []
    backlog_tasks = []
    sprint_progress = 0
    completed_tasks_count = 0
    incomplete_tasks_count = 0
    todo_tasks_count = 0

    task_prefetch = Prefetch(
        'sprint_tasks',
        queryset=SprintTask.objects.select_related(
            'task', 'task__feature', 'task__assignee'
        ).prefetch_related(
            Prefetch(
                'task__comments',
                queryset=TaskComment.objects.select_related('author').order_by('-created_at'),
            )
        ).order_by('task__is_completed', 'task__is_incomplete', 'order', 'task__priority'),
    )

    if active_project:
        features = active_project.features.all().order_by('is_completed', 'priority', 'title')
        sprints = list(active_project.sprints.prefetch_related(task_prefetch))

        selected_sprint_id = request.GET.get('sprint_id')
        if selected_sprint_id:
            active_sprint = next(
                (s for s in sprints if str(s.id) == str(selected_sprint_id)), None
            )
        elif sprints:
            active_sprint = sprints[0]

        if active_sprint:
            sprint_tasks = list(active_sprint.sprint_tasks.all())
            total = len(sprint_tasks)
            if total > 0:
                completed_tasks_count = sum(1 for st in sprint_tasks if st.task.is_completed)
                incomplete_tasks_count = sum(
                    1 for st in sprint_tasks if not st.task.is_completed and st.task.is_incomplete
                )
                todo_tasks_count = total - completed_tasks_count - incomplete_tasks_count
                sprint_progress = round((completed_tasks_count / total) * 100)

            assigned_ids = [st.task_id for st in sprint_tasks]
            backlog_tasks = (
                Task.objects.filter(feature__project=active_project)
                .exclude(id__in=assigned_ids)
                .select_related('feature', 'assignee')
                .order_by('is_completed', 'is_incomplete', 'priority', '-created_at')
            )
        else:
            backlog_tasks = (
                Task.objects.filter(feature__project=active_project)
                .select_related('feature', 'assignee')
                .order_by('is_completed', 'is_incomplete', 'priority', '-created_at')
            )

    context = {
        'projects': projects,
        'active_project': active_project,
        'is_project_manager': is_project_manager,
        'team_users': team_users,
        'features': features,
        'sprints': sprints,
        'active_sprint': active_sprint,
        'sprint_tasks': sprint_tasks,
        'backlog_tasks': backlog_tasks,
        'sprint_progress': sprint_progress,
        'completed_tasks_count': completed_tasks_count,
        'incomplete_tasks_count': incomplete_tasks_count,
        'todo_tasks_count': todo_tasks_count,
        'priority_choices': Task.PRIORITY_CHOICES,
    }
    return render(request, 'projects/sprint_dashboard.html', context)


@login_required
def projects_dashboard(request):
    projects = _get_accessible_projects_qs(request)

    project_id = request.GET.get('project_id')
    active_project = None
    if project_id:
        active_project = get_object_or_404(projects, id=project_id)
    elif projects.exists():
        active_project = projects.first()

    if request.method == 'POST' and 'comment_text' in request.POST:
        feature_id = request.POST.get('feature_id')
        comment_text = (request.POST.get('comment_text') or '').strip()

        if feature_id and comment_text:
            feature = get_object_or_404(
                Feature, id=feature_id, project__in=projects
            )
            FeatureComment.objects.create(feature=feature, comment=comment_text, user= request.user)
            messages.success(request, "Observación añadida a la bitácora con éxito.")
            return redirect(f"{request.path}?project_id={active_project.id if active_project else ''}")

    features = []
    charges = []
    if active_project:
        features = (
            active_project.features.all()
            .annotate(
                ultima_actividad=Coalesce(
                    Max('comments__created_at'),
                    F('created_at'),
                )
            )
            .prefetch_related('comments')
            .order_by('is_completed', '-ultima_actividad')
        )
        charges = active_project.charges.all().order_by('due_date')

    upcoming_alerts = ProjectCharge.objects.filter(
        project__in=projects,
        is_paid=False,
        alert_enabled=True,
    ).order_by('due_date')[:5]

    context = {
        'projects': projects,
        'active_project': active_project,
        'is_project_manager': active_project.is_manager(request.user) if active_project else False,
        'features': features,
        'charges': charges,
        'upcoming_alerts': upcoming_alerts,
    }
    return render(request, 'projects/dashboard.html', context)


class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        kwargs['family_group'] = _get_active_family_group(self.request)
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        family_group = _get_active_family_group(self.request)
        if family_group:
            form.instance.family_group = family_group
        if not form.instance.project_manager:
            form.instance.project_manager = self.request.user
        messages.success(self.request, "Proyecto creado exitosamente.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.id}"


class FeatureCreateView(LoginRequiredMixin, CreateView):
    model = Feature
    form_class = FeatureForm
    template_name = 'projects/feature_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = get_object_or_404(
            _get_accessible_projects_qs(self.request),
            id=self.kwargs.get('project_id'),
        )
        return context

    def form_valid(self, form):
        project_id = self.kwargs.get('project_id')
        project = get_object_or_404(
            _get_accessible_projects_qs(self.request),
            id=project_id,
        )
        form.instance.project = project
        messages.success(self.request, f"Funcionalidad '{form.instance.title}' añadida.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.kwargs.get('project_id')}"


@login_required
def toggle_feature_status(request, feature_id):
    feature = get_object_or_404(
        Feature, id=feature_id, project__in=_get_accessible_projects_qs(request)
    )
    feature.is_completed = not feature.is_completed
    feature.save()

    estado = "completada" if feature.is_completed else "marcada como pendiente"
    messages.info(request, f"Funcionalidad '{feature.title}' {estado}.")

    return HttpResponseRedirect(f"{reverse_lazy('projects:dashboard')}?project_id={feature.project.id}")


class ProjectChargeCreateView(LoginRequiredMixin, CreateView):
    model = ProjectCharge
    fields = ['concept', 'charge_type', 'amount', 'due_date', 'is_recurrent', 'alert_enabled']
    template_name = 'projects/charge_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = get_object_or_404(
            _get_accessible_projects_qs(self.request),
            id=self.kwargs.get('project_id'),
        )
        return context

    def form_valid(self, form):
        project_id = self.kwargs.get('project_id')
        project = get_object_or_404(
            _get_accessible_projects_qs(self.request),
            id=project_id,
        )
        form.instance.project = project
        messages.success(self.request, "Cobro/Servicio registrado con éxito.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.kwargs.get('project_id')}"


class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'

    def get_queryset(self):
        qs = Project.objects.filter(
            Q(owner=self.request.user) | Q(project_manager=self.request.user)
        ).distinct()
        active_family_group = _get_active_family_group(self.request)
        if active_family_group:
            qs = qs.filter(family_group=active_family_group)
        return qs

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        kwargs['family_group'] = (
            self.object.family_group
            if getattr(self, 'object', None) and self.object.family_group
            else _get_active_family_group(self.request)
        )
        return kwargs

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.id}"


@login_required
def toggle_charge_paid(request, charge_id):
    charge = get_object_or_404(
        ProjectCharge, id=charge_id, project__in=_get_accessible_projects_qs(request)
    )
    charge.is_paid = not charge.is_paid
    charge.save()

    estado = "pagado" if charge.is_paid else "marcado como pendiente"
    messages.info(request, f"El cobro '{charge.concept}' fue {estado}.")
    return HttpResponseRedirect(f"{reverse_lazy('projects:dashboard')}?project_id={charge.project.id}")


class ProjectChargeUpdateView(LoginRequiredMixin, UpdateView):
    model = ProjectCharge
    form_class = ProjectChargeForm
    template_name = 'projects/charge_form.html'

    def get_queryset(self):
        return ProjectCharge.objects.filter(
            project__in=_get_accessible_projects_qs(self.request)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = self.object.project
        return context

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.project.id}"


class FeatureUpdateView(LoginRequiredMixin, UpdateView):
    model = Feature
    form_class = FeatureForm
    template_name = 'projects/feature_form.html'

    def get_queryset(self):
        return Feature.objects.filter(
            project__in=_get_accessible_projects_qs(self.request)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_project'] = self.object.project
        return context

    def form_valid(self, form):
        messages.success(self.request, f"Funcionalidad '{form.instance.title}' modificada con éxito.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse_lazy('projects:dashboard')}?project_id={self.object.project.id}"
