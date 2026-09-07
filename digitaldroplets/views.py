from django.shortcuts import render, redirect

# Create your views here.
from django.conf import settings
from pydo import Client

from datetime import datetime

from django.http import HttpResponse
from django.contrib.auth.decorators import login_required 

from django.contrib import messages
from .services import (
    get_client, 
    crear_instancia_desde_snapshot, 
    redimensionar_droplet, 
    agregar_block_storage
)

@login_required
def descargar_factura_pdf_view(request, invoice_id):
    client = Client(token=settings.DO_ACCESS_TOKEN)
    try:
        # Pydo tiene un método específico que nos devuelve los bytes del PDF
        pdf_content = client.invoices.get_pdf_by_uuid(invoice_uuid=invoice_id)
        
        # Preparamos la respuesta HTTP como un archivo PDF
        response = HttpResponse(pdf_content, content_type='application/pdf')
        # Obligamos al navegador a descargar el archivo con este nombre
        response['Content-Disposition'] = f'attachment; filename="DO_factura_{invoice_id}.pdf"'
        
        return response
    except Exception as e:
        messages.error(request, f"No se pudo descargar el PDF: {e}")
        return redirect('digital:lista_droplets')

@login_required
def upgrade_servidor_view(request, droplet_id):
    if request.method == 'POST':
        nuevo_tamano = request.POST.get('tamano', 's-2vcpu-4gb')
        try:
            redimensionar_droplet(droplet_id, nuevo_tamano)
            messages.success(request, 'Iniciando el apagado y upgrade del servidor. Revisa en unos minutos.')
        except Exception as e:
            messages.error(request, f'Error en el upgrade: {e}')
            
    return redirect('digital:lista_droplets')


@login_required
def agregar_disco_view(request, droplet_id):
    if request.method == 'POST':
        nombre_disco = request.POST.get('nombre_disco', f'volumen-{droplet_id}')
        tamano_gb = int(request.POST.get('tamano_gb', 50))
        
        try:
            # Asegúrate de que la región sea la misma donde está tu droplet
            agregar_block_storage(droplet_id, nombre_disco, gigabytes=tamano_gb, region='nyc3')
            messages.success(request, f'Volumen {nombre_disco} de {tamano_gb}GB adjuntado al servidor.')
        except Exception as e:
            messages.error(request, f'Error al agregar Block Storage: {e}')
            
    return redirect('digital:lista_droplets')



@login_required
def droplet_detalle_view(request, droplet_id):
    client = Client(token=settings.DO_ACCESS_TOKEN)
    try:
        resp_droplet = client.droplets.get(droplet_id=droplet_id)
        droplet = resp_droplet.get('droplet')
    except Exception as e:
        messages.error(request, f"Error al obtener información: {e}")
        return redirect('digital:lista_droplets')

    return render(request, 'digitaldroplets/droplet_detalle.html', {'droplet': droplet})

@login_required
def eliminar_servidor_view(request, droplet_id):
    if request.method == 'POST':
        client = Client(token=settings.DO_ACCESS_TOKEN)
        try:
            # Mandamos la orden de destrucción
            client.droplets.destroy(droplet_id=droplet_id)
            messages.success(request, 'El servidor ha sido destruido permanentemente.')
        except Exception as e:
            messages.error(request, f'Error al intentar eliminar el servidor: {e}')
            
    return redirect('digital:lista_droplets')

@login_required
def lista_droplets_view(request):
    client = Client(token=settings.DO_ACCESS_TOKEN)
    
    try:
        # 1. Obtener todos los droplets y snapshots
        resp_droplets = client.droplets.list()
        todos_droplets = resp_droplets.get('droplets', [])
        
        resp_snapshots = client.snapshots.list(resource_type='droplet')
        snapshots = resp_snapshots.get('snapshots', [])
        
        # 2. Obtener métricas financieras y de cuenta
        balance_info = client.balance.get() 
        resp_account = client.account.get()
        account_info = resp_account.get('account', {})
        
        # 3. Historial de facturas
        resp_invoices = client.invoices.list()
        facturas = resp_invoices.get('invoices', [])
   
        
        # 4. Proyectos y agrupación de Droplets
        resp_proyectos = client.projects.list()
        lista_proyectos = resp_proyectos.get('projects', [])
        
        proyectos_data = []
        droplets_asignados_ids = set()

        for p in lista_proyectos:
            # Consultar qué recursos pertenecen a este proyecto
            resp_recursos = client.projects.list_resources(project_id=p['id'])
            recursos = resp_recursos.get('resources', [])
            
            droplets_del_proyecto = []
            for r in recursos:
                if r['urn'].startswith('do:droplet:'):
                    droplet_id = int(r['urn'].split(':')[-1])
                    droplets_asignados_ids.add(droplet_id)
                    
                    # Buscar la info completa del droplet
                    d_full = next((d for d in todos_droplets if d['id'] == droplet_id), None)
                    if d_full:
                        droplets_del_proyecto.append(d_full)
            
            proyectos_data.append({
                'id': p['id'],
                'name': p['name'],
                'droplets': droplets_del_proyecto
            })

        # Agrupar droplets que no tengan proyecto asignado (por si acaso)
        droplets_sin_proyecto = [d for d in todos_droplets if d['id'] not in droplets_asignados_ids]
        
    except Exception as e:
        todos_droplets = []
        snapshots = []
        balance_info = {}
        account_info = {}
        facturas = []
        proyectos_data = []
        lista_proyectos = []
        droplets_sin_proyecto = []
        print(f"Error al conectar con DigitalOcean: {e}")
        
    context = {
        'total_droplets_count': len(todos_droplets),
        'snapshots': snapshots,
        'balance_info': balance_info,
        'account_info': account_info,
        'facturas': facturas,
        'proyectos_data': proyectos_data,
        'lista_proyectos': lista_proyectos,
        'droplets_sin_proyecto': droplets_sin_proyecto
    }
    
    return render(request, 'digitaldroplets/lista_droplets.html', context)

@login_required
def crear_servidor_view(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        snapshot_id = request.POST.get('snapshot_id')
        nombre_proyecto = request.POST.get('proyecto_nombre') # Capturamos el proyecto dinámico
        
        try:
            client = Client(token=settings.DO_ACCESS_TOKEN)
            resp_snap = client.snapshots.get(snapshot_id=snapshot_id)
            snapshot_data = resp_snap.get('snapshot', {})
            
            regiones = snapshot_data.get('regions', [])
            region_correcta = regiones[0] if regiones else 'nyc3'
            
            # Pasamos el nombre del proyecto dinámico
            crear_instancia_desde_snapshot(
                nombre, 
                snapshot_id, 
                region=region_correcta,
                nombre_proyecto=nombre_proyecto
            )
            
            messages.success(request, f'Iniciando la creación del servidor "{nombre}" en el proyecto {nombre_proyecto}.')
        except Exception as e:
            messages.error(request, f'Error al crear la instancia: {str(e)}')
            
    return redirect('digital:lista_droplets')

@login_required
def crear_snapshot_view(request, droplet_id):
    if request.method == 'POST':
        client = Client(token=settings.DO_ACCESS_TOKEN)
        droplet_name = request.POST.get('droplet_name', f'droplet-{droplet_id}')
        
        # Generamos un nombre único para el snapshot usando la fecha actual
        fecha_str = datetime.now().strftime('%Y-%m-%d-%H%M%S')
        snapshot_name = f"snap-{droplet_name}-{fecha_str}"
        
        try:
            # Solicitamos la creación del snapshot a DigitalOcean
            req = {
                "type": "snapshot",
                "name": snapshot_name
            }
            client.droplet_actions.post(droplet_id=droplet_id, body=req)
            
            # Usamos el sistema de mensajes de Django que ya tienes en tu base.html
            messages.success(request, f'Se ha iniciado la creación del snapshot "{snapshot_name}". Esto puede demorar unos minutos.')
            
        except Exception as e:
            messages.error(request, f'Error al solicitar el snapshot: {str(e)}')
            
    return redirect('digital:lista_droplets')