import os
from cloudflare import Cloudflare

from django.conf import settings

# Inicializa el cliente. Automáticamente lee os.environ.get("CLOUDFLARE_API_TOKEN")
client = Cloudflare()

def obtener_detalles_zona(zone_id):
    """Obtiene la información general de un dominio específico."""
    return client.zones.get(zone_id=zone_id)

def listar_registros_dns(zone_id):
    """Obtiene todos los registros DNS de la zona."""
    # Retorna un generador/lista con los registros (A, CNAME, TXT, etc.)
    return list(client.dns.records.list(zone_id=zone_id))

def crear_registro_dns(zone_id, nombre, ip, proxied=True):
    """Crea un nuevo registro tipo A (subdominio)."""
    return client.dns.records.create(
        zone_id=zone_id,
        type="A",
        name=nombre,
        content=ip,
        proxied=proxied
    )

def eliminar_registro_dns(zone_id, record_id):
    """Elimina un registro DNS existente."""
    return client.dns.records.delete(
        zone_id=zone_id,
        dns_record_id=record_id
    )

def obtener_dominios_activos():
    """Obtiene la lista de dominios (zonas) administrados en tu cuenta."""
    try:
        # El SDK v4 retorna un objeto iterable con tus zonas
        return list(client.zones.list())
    except Exception as e:
        print(f"Error al obtener zonas: {e}")
        return []

def obtener_resumen_facturacion(account_id):
    """Obtiene el historial reciente de facturación."""
    try:
        # Traemos las facturas y tomamos las últimas 5 para el dashboard
        facturas = client.billing.history.list(account_id=account_id)
        return list(facturas)[:5]
    except Exception as e:
        print(f"Error al obtener facturación: {e}")
        return []

def chequear_disponibilidad_tlds(palabra):
    """
    Toma una palabra y verifica su disponibilidad en varios TLDs.
    """
    account_id = settings.CLOUDFLARE_ACCOUNT_ID
    # Lista de extensiones populares que quieres ofrecer
    tlds = ['com', 'net', 'org', 'dev', 'uk', 'io']
    resultados = []
    
    for tld in tlds:
        dominio_completo = f"{palabra}.{tld}"
        try:
            resp = client.registrar.domains.get(
                account_id=account_id,
                domain_name=dominio_completo
            )
            resultados.append({
                'dominio': dominio_completo,
                'disponible': resp.available,
                'soportado': resp.supported_tld,
                'precio': getattr(resp, 'price', None)
            })
        except Exception:
            # Si un TLD falla (ej. formato no soportado), pasamos al siguiente
            pass
            
    return resultados


def chequear_disponibilidad(dominio):
    """
    Verifica si un dominio está disponible para registro en Cloudflare.
    """
    account_id = settings.CLOUDFLARE_ACCOUNT_ID
    
    try:
        # El endpoint de Cloudflare evalúa el nombre exacto
        # Retorna información sobre disponibilidad, precio y si es soportado
        respuesta = client.registrar.domains.get(
            account_id=account_id,
            domain_name=dominio
        )
        return respuesta
    except Exception as e:
        # Manejamos el error si el dominio no es válido o la API falla
        return {"error": str(e)}
    
    
def apuntar_subdominio(zone_id, nombre_subdominio, ip_destino):
    """Apunta un subdominio a la IP de un servidor protegiéndolo con Cloudflare."""
    registro = client.dns.records.create(
        zone_id=zone_id,
        type="A",
        name=nombre_subdominio,
        content=ip_destino,
        proxied=True  # Mantiene activa la CDN y protección de Cloudflare
    )
    return registro

def registrar_dominio(account_id, nuevo_dominio):
    """
    Ejecuta la compra del dominio a precio de costo.
    Como tu proyecto gestiona los pedidos y pagos de forma manual sin pasarelas 
    automatizadas, ejecuta esta función SOLO después de haber validado el pago.
    """
    respuesta = client.registrar.domains.register(
        account_id=account_id,
        domain_name=nuevo_dominio
    )
    return respuesta

def obtener_facturas(account_id):
    """Devuelve la lista paginada de todos los cobros en la cuenta."""
    facturas = client.billing.history.list(
        account_id=account_id
    )
    return facturas