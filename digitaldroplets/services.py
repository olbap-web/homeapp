from django.conf import settings
from pydo import Client

def get_client():
    """Inicializa y retorna el cliente de DigitalOcean."""
    return Client(token=settings.DO_ACCESS_TOKEN)

def asignar_a_proyecto(client, droplet_id, nombre_proyecto):
    """
    Busca un proyecto por su nombre exacto en DigitalOcean y mueve el droplet ahí.
    """
    try:
        # 1. Obtener todos tus proyectos
        resp_proyectos = client.projects.list()
        proyectos = resp_proyectos.get('projects', [])
        
        # 2. Buscar el ID del proyecto que coincida con el nombre
        proyecto_id = None
        for p in proyectos:
            if p['name'] == nombre_proyecto:
                proyecto_id = p['id']
                break
                
        # 3. Si existe el proyecto, movemos el recurso
        if proyecto_id:
            recurso_urn = f"do:droplet:{droplet_id}"
            
            client.projects.assign_resources(
                project_id=proyecto_id,
                body={"resources": [recurso_urn]}
            )
            print(f"Éxito: Servidor movido al proyecto '{nombre_proyecto}'")
        else:
            print(f"Advertencia: No se encontró un proyecto llamado '{nombre_proyecto}'")
            
    except Exception as e:
        print(f"Error al intentar asignar al proyecto: {e}")

def crear_instancia_desde_snapshot(nombre_instancia, snapshot_id, region='nyc3', size='s-1vcpu-1gb', nombre_proyecto="Mi Proyecto"):
    """
    Crea el droplet y opcionalmente lo mueve al proyecto especificado.
    """
    client = get_client()
    
    # 1. Obtenemos las llaves SSH
    try:
        resp_keys = client.ssh_keys.list()
        llaves_ssh = [key['id'] for key in resp_keys.get('ssh_keys', [])]
    except Exception:
        llaves_ssh = [] 
    
    # 2. Creamos el Droplet
    req = {
        "name": nombre_instancia,
        "region": region,
        "size": size,
        "image": snapshot_id,
        "ssh_keys": llaves_ssh,
        "backups": False,
        "ipv6": False
    }
    
    respuesta = client.droplets.create(body=req)
    droplet_creado = respuesta.get('droplet')
    
    # 3. NUEVO: Lo asignamos al proyecto de DigitalOcean inmediatamente
    if droplet_creado and nombre_proyecto:
        asignar_a_proyecto(client, droplet_creado['id'], nombre_proyecto)
        
    return droplet_creado

def redimensionar_droplet(droplet_id, nuevo_tamano='s-2vcpu-4gb'):
    """
    Hace un upgrade de la máquina. 
    DigitalOcean requiere que el droplet esté apagado para esto.
    """
    client = get_client()
    
    # 1. Solicitar el apagado
    # (Más adelante automatizaremos con Celery la espera antes del paso 2)
    client.droplet_actions.post(
        droplet_id=droplet_id, 
        body={"type": "power_off"}
    )
    
    # 2. Solicitar el resize
    # disk=True aumenta tanto RAM/CPU como el disco duro.
    respuesta_resize = client.droplet_actions.post(
        droplet_id=droplet_id,
        body={
            "type": "resize",
            "size": nuevo_tamano,
            "disk": True 
        }
    )
    
    return respuesta_resize.get('action')

def agregar_block_storage(droplet_id, nombre_disco, gigabytes=50, region='nyc3'):
    """
    Crea un nuevo volumen (disco) y lo adjunta al droplet.
    """
    client = get_client()
    
    # 1. Crear el Volumen
    req_volumen = {
        "size_gigabytes": gigabytes,
        "name": nombre_disco,
        "region": region,
    }
    resp_crear = client.volumes.create(body=req_volumen)
    volumen_id = resp_crear['volume']['id']
    
    # 2. Adjuntar el Volumen al Droplet
    req_adjuntar = {
        "type": "attach",
        "droplet_id": droplet_id
    }
    resp_adjuntar = client.volume_actions.post(
        volume_id=volumen_id, 
        body=req_adjuntar
    )
    
    return resp_adjuntar.get('action')