from django.shortcuts import render, redirect

# Create your views here.
from django.conf import settings
from pydo import Client

from datetime import datetime


from django.contrib.auth.decorators import login_required 

from django.contrib import messages
from .services import crear_instancia_desde_snapshot, redimensionar_droplet, agregar_block_storage

@login_required
def crear_servidor_view(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        snapshot_id = request.POST.get('snapshot_id') 
        
        try:
            # 1. Instanciamos el cliente para consultar el snapshot
            client = Client(token=settings.DO_ACCESS_TOKEN)
            resp_snap = client.snapshots.get(snapshot_id=snapshot_id)
            snapshot_data = resp_snap.get('snapshot', {})
            
            # 2. Obtenemos la primera región donde el snapshot esté disponible
            regiones = snapshot_data.get('regions', [])
            region_correcta = regiones[0] if regiones else 'nyc3'
            
            # 3. Llamamos al servicio pasándole la región correcta dinámicamente
            crear_instancia_desde_snapshot(
                                        nombre, 
                                        snapshot_id, 
                                        region=region_correcta,
                                        nombre_proyecto="OlbapDevSystems"
                                           )
            
            messages.success(request, f'Iniciando la creación del servidor "{nombre}" en la región {region_correcta.upper()}.')
        except Exception as e:
            messages.error(request, f'Error al crear la instancia: {str(e)}')
            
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
        # 1. Obtener los droplets
        resp_droplets = client.droplets.list()
        droplets = resp_droplets.get('droplets', [])
        
        # 2. Obtener los snapshots (imágenes base del usuario)
        # resource_type='droplet' filtra para no traer snapshots de volúmenes extra
        resp_snapshots = client.snapshots.list(resource_type='droplet')
        snapshots = resp_snapshots.get('snapshots', [])
        
    except Exception as e:
        droplets = []
        snapshots = []
        print(f"Error al conectar con DigitalOcean: {e}")
        
    context = {
        'droplets': droplets,
        'snapshots': snapshots
    }
    
    return render(request, 'digitaldroplets/lista_droplets.html', context)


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