# cloudflare_manager/views.py
from django.shortcuts import render
from django.conf import settings
from django.contrib.auth.decorators import login_required
from .services import obtener_dominios_activos, obtener_resumen_facturacion, chequear_disponibilidad_tlds
from .services import (
    obtener_detalles_zona, 
    listar_registros_dns, 
    crear_registro_dns, 
    eliminar_registro_dns
)
@login_required
def dashboard_cloudflare_view(request):
    account_id = settings.CLOUDFLARE_ACCOUNT_ID
    
    dominios = obtener_dominios_activos()
    facturas = obtener_resumen_facturacion(account_id)
    
    context = {
        'dominios': dominios,
        'facturas': facturas,
    }
    return render(request, 'cloudflare_manager/dashboard.html', context)

@login_required
def buscar_dominios_view(request):
    query = request.GET.get('q', '').strip().lower()
    
    # Si el usuario escribe "miempresa.com", le quitamos el ".com" 
    # para usar solo la palabra base en nuestra búsqueda múltiple
    if "." in query:
        query = query.split(".")[0]
        
    resultados = []
    if query:
        resultados = chequear_disponibilidad_tlds(query)

    return render(request, 'cloudflare_manager/buscar_dominio.html', {
        'query': query,
        'resultados': resultados
    })
    
@login_required
def configuracion_dominio_view(request, zone_id):
    # Esta vista la dejaremos preparada para cuando hagamos la gestión de subdominios
    return render(request, 'cloudflare_manager/configuracion_dominio.html', {'zone_id': zone_id})




@login_required
def configuracion_dominio_view(request, zone_id):
    # Si se envía el formulario para crear un subdominio
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        ip = request.POST.get('ip')
        # Si el checkbox está marcado, request.POST.get devuelve 'on'
        proxied = request.POST.get('proxied') == 'on' 
        
        try:
            crear_registro_dns(zone_id, nombre, ip, proxied)
            messages.success(request, f'Subdominio "{nombre}" creado y apuntado a {ip}.')
        except Exception as e:
            messages.error(request, f'Error al crear el registro DNS: {e}')
            
        return redirect('cloudflare:configurar_dominio', zone_id=zone_id)

    # Lógica para peticiones GET (mostrar la página)
    try:
        zona = obtener_detalles_zona(zone_id)
        registros = listar_registros_dns(zone_id)
    except Exception as e:
        messages.error(request, f'Error al conectar con Cloudflare: {e}')
        return redirect('cloudflare:dashboard')

    context = {
        'zona': zona,
        'registros': registros,
        'zone_id': zone_id
    }
    return render(request, 'cloudflare_manager/configuracion_dominio.html', context)


@login_required
def eliminar_registro_view(request, zone_id, record_id):
    """Vista para procesar la eliminación de un registro."""
    if request.method == 'POST':
        try:
            eliminar_registro_dns(zone_id, record_id)
            messages.success(request, 'Registro DNS eliminado exitosamente.')
        except Exception as e:
            messages.error(request, f'Error al eliminar el registro: {e}')
            
    return redirect('cloudflare:configurar_dominio', zone_id=zone_id)