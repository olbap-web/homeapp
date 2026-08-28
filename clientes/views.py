from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from .forms import RegistroClienteForm

from families.models import FamilyGroup, Membership

def registro_cliente_view(request):
    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            # 1. Guardamos al nuevo usuario en la base de datos
            nuevo_usuario = form.save()
            
            # 2. Buscamos el grupo centralizado llamado "Cliente"
            try:
                # Asegúrate de que el nombre coincida exactamente con cómo lo creaste en BD
                grupo_cliente = FamilyGroup.objects.get(name="Cliente")
                
                # 3. Lo añadimos a la relación ManyToMany del grupo
                grupo_cliente.members.add(nuevo_usuario)
                
                # 4. Creamos su Membresía con el rol de familiar (MEMBER)
                Membership.objects.create(
                    user=nuevo_usuario,
                    group=grupo_cliente,
                    role="MEMBER",
                    is_active=True
                )
            except FamilyGroup.DoesNotExist:
                # Prevención de errores por si el grupo llega a ser borrado o cambia de nombre
                messages.warning(request, "Tu cuenta fue creada, pero hubo un problema asignando tu perfil. Contacta a soporte.")
            
            # 5. Autenticamos al usuario automáticamente
            login(request, nuevo_usuario)
            
            messages.success(request, f'¡Bienvenido {nuevo_usuario.username}! Tu registro fue exitoso.')
            
            # Redirigimos al futuro dashboard
            # return redirect('clientes:dashboard')
            return redirect('dashboard') # Temporal al home mientras armamos el dashboard
    else:
        form = RegistroClienteForm()
        
    return render(request, 'clientes/registro.html', {'form': form})