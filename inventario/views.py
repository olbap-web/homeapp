from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from .models import (
    Carrito,
    CarritoItem,
    Categoria,
    Inventario,
    MovimientoInventario,
    Producto,
    ProductoTipo,
)

from collections import OrderedDict


class FamilyGroupMixin:
    """
    Mixin de seguridad Multi-Tenant:
    Asegura que todas las consultas y guardados se aíslen por el Grupo Familiar de la sesión activa.
    """

    def get_family_group(self):
        active_session = getattr(self.request, "active_session", None)
        return active_session.family_group if active_session else None

    def get_queryset(self):
        qs = super().get_queryset()
        fg = self.get_family_group()
        if fg:
            return qs.filter(family_group=fg)
        return qs.none()

    def form_valid(self, form):
        fg = self.get_family_group()
        if fg and hasattr(form, "instance") and hasattr(form.instance, "family_group"):
            form.instance.family_group = fg
        return super().form_valid(form)


def _get_or_create_carrito_activo(family_group, usuario=None):
    carrito = (
        Carrito.objects.filter(
            family_group=family_group,
            estado=Carrito.EstadoCarrito.ACTIVO,
            is_active=True,
        )
        .order_by("-created_at")
        .first()
    )
    if not carrito:
        carrito = Carrito.objects.create(
            family_group=family_group,
            usuario=usuario,
            estado=Carrito.EstadoCarrito.ACTIVO,
        )
    return carrito


# =============================================================================
# INVENTARIO PRIVADO DEL GRUPO FAMILIAR Y MOVIMIENTOS
# =============================================================================


class InventarioListView(LoginRequiredMixin, FamilyGroupMixin, ListView):
    model = Inventario
    template_name = "inventario/panel.html"
    context_object_name = "inventarios"

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(is_active=True)
            .select_related(
                "producto",
                "producto__categoria_producto",
                "producto__tipo_producto",
            )
            .order_by("producto__nombre")
        )

        query = self.request.GET.get("q", "").strip()
        solo_bajo_stock = self.request.GET.get("bajo_stock") == "1"

        if query:
            qs = qs.filter(producto__nombre__icontains=query)
        if solo_bajo_stock:
            qs = qs.filter(cantidad__lte=F("stock_minimo"))

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fg = self.get_family_group()

        bajo_stock_count = (
            Inventario.objects.filter(
                family_group=fg,
                is_active=True,
                cantidad__lte=F("stock_minimo"),
            ).count()
            if fg
            else 0
        )

        movimientos_recientes = (
            MovimientoInventario.objects.filter(
                inventario__family_group=fg,
                is_active=True,
            )
            .select_related("inventario__producto", "usuario")[:15]
            if fg
            else MovimientoInventario.objects.none()
        )

        carrito = (
            _get_or_create_carrito_activo(fg, self.request.user) if fg else None
        )

        grupos_cat = OrderedDict()
        sin_categoria_items = []

        for inv in context["inventarios"]:
            cat = inv.producto.categoria_producto
            if cat:
                if cat.id not in grupos_cat:
                    grupos_cat[cat.id] = {
                        "id": cat.id,
                        "nombre": cat.nombre,
                        "items": [],
                    }
                grupos_cat[cat.id]["items"].append(inv)
            else:
                sin_categoria_items.append(inv)

        categorias_inventario = sorted(
            grupos_cat.values(),
            key=lambda g: g["nombre"].lower(),
        )
        if sin_categoria_items:
            categorias_inventario.append(
                {
                    "id": None,
                    "nombre": "Sin categoría",
                    "items": sin_categoria_items,
                }
            )

        context.update(
            {
                "grupo_familiar": fg,
                "categorias_inventario": categorias_inventario,
                "bajo_stock_count": bajo_stock_count,
                "solo_bajo_stock": self.request.GET.get("bajo_stock") == "1",
                "filtro_q": self.request.GET.get("q", "").strip(),
                "movimientos_recientes": movimientos_recientes,
                "carrito": carrito,
                "tipos_movimiento": MovimientoInventario.TipoMovimiento.choices,
            }
        )
        return context


class ProductoUpdateView(LoginRequiredMixin, FamilyGroupMixin, UpdateView):
    """
    Modifica un producto del catálogo global (nombre, categoría, tipo o precio referencial).
    """

    model = Producto
    template_name = "inventario/editar_producto.html"
    fields = ["nombre", "categoria_producto", "tipo_producto", "categoria_gasto", "monto"]
    context_object_name = "producto"
    success_url = reverse_lazy("inventario:panel")

    def get_queryset(self):
        # Producto es catálogo global compartido; no depende de family_group
        return Producto.objects.filter(is_active=True).select_related(
            "categoria_producto", "tipo_producto", "categoria_gasto"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "grupo_familiar": self.get_family_group(),
                "categorias": Categoria.objects.filter(is_active=True),
                "tipos": ProductoTipo.objects.filter(is_active=True),
            }
        )
        return context

    def form_valid(self, form):
        nombre = (form.cleaned_data.get("nombre") or "").strip()
        if not nombre:
            messages.error(self.request, "El nombre del producto es obligatorio.")
            return self.form_invalid(form)

        form.instance.nombre = nombre
        try:
            response = super().form_valid(form)
        except IntegrityError:
            messages.error(
                self.request,
                "Ya existe otro producto con ese mismo nombre y tipo en el catálogo.",
            )
            return self.form_invalid(form)

        messages.success(
            self.request, f"Producto '{self.object.nombre}' actualizado."
        )
        return response

class RegistrarMovimientoView(LoginRequiredMixin, FamilyGroupMixin, View):
    """Registra ENTRADA, SALIDA o AJUSTE sobre un ítem del inventario del grupo familiar."""

    def post(self, request, inventario_id, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:panel")

        tipo = request.POST.get("tipo", MovimientoInventario.TipoMovimiento.ENTRADA)
        motivo = request.POST.get("motivo", "").strip()

        try:
            cantidad = int(request.POST.get("cantidad", "0"))
        except (TypeError, ValueError):
            messages.error(request, "La cantidad debe ser un número entero.")
            return redirect("inventario:panel")

        valid_tipos = {choice[0] for choice in MovimientoInventario.TipoMovimiento.choices}
        if tipo not in valid_tipos:
            messages.error(request, "Tipo de movimiento inválido.")
            return redirect("inventario:panel")

        # if tipo == MovimientoInventario.TipoMovimiento.AJUSTE:
        #     if cantidad < 0:
        #         messages.error(request, "El stock ajustado no puede ser negativo.")
        #         return redirect("inventario:panel")
        elif cantidad <= 0:
            messages.error(request, "La cantidad debe ser mayor que cero.")
            return redirect("inventario:panel")

        with transaction.atomic():
            inv = get_object_or_404(
                Inventario.objects.select_for_update().select_related("producto"),
                pk=inventario_id,
                family_group=fg,
                is_active=True,
            )

            if tipo == MovimientoInventario.TipoMovimiento.ENTRADA:
                inv.cantidad = inv.cantidad + cantidad
                delta_registrado = cantidad
            elif tipo == MovimientoInventario.TipoMovimiento.SALIDA:
                if inv.cantidad < cantidad:
                    messages.error(
                        request,
                        f"Stock insuficiente de '{inv.producto.nombre}' (disponible: {inv.cantidad}).",
                    )
                    return redirect("inventario:panel")
                inv.cantidad = inv.cantidad - cantidad
                delta_registrado = cantidad
            else:  # AJUSTE
                delta_registrado = abs(cantidad - inv.cantidad)
                inv.cantidad = cantidad

            inv.save(update_fields=["cantidad", "updated_at"])

            MovimientoInventario.objects.create(
                inventario=inv,
                tipo=tipo,
                cantidad=delta_registrado,
                motivo=motivo or dict(MovimientoInventario.TipoMovimiento.choices).get(tipo, tipo),
                usuario=request.user,
            )

        messages.success(
            request,
            f"Stock actualizado para '{inv.producto.nombre}': {inv.cantidad} unidades.",
        )
        return redirect("inventario:panel")


class ActualizarStockMinimoView(LoginRequiredMixin, FamilyGroupMixin, View):
    def post(self, request, inventario_id, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:panel")

        inventario = get_object_or_404(
            Inventario,
            pk=inventario_id,
            family_group=fg,
            is_active=True,
        )

        try:
            minimo = max(0, int(request.POST.get("stock_minimo", "0")))
        except (TypeError, ValueError):
            messages.error(request, "El stock mínimo debe ser un número válido.")
            return redirect("inventario:panel")

        inventario.stock_minimo = minimo
        inventario.save(update_fields=["stock_minimo", "updated_at"])
        messages.success(
            request,
            f"Stock mínimo de '{inventario.producto.nombre}' fijado en {minimo}.",
        )
        return redirect("inventario:panel")


# =============================================================================
# CATÁLOGO GLOBAL DE PRODUCTOS
# =============================================================================


class CatalogoProductoListView(LoginRequiredMixin, FamilyGroupMixin, ListView):
    """Catálogo global compartido entre todos los grupos familiares."""

    model = Producto
    template_name = "inventario/catalogo.html"
    context_object_name = "productos"

    def get_queryset(self):
        qs = (
            Producto.objects.filter(is_active=True)
            .select_related("categoria_producto", "tipo_producto", "categoria_gasto")
            .order_by("nombre")
        )

        query = self.request.GET.get("q", "").strip()
        categoria_id = self.request.GET.get("categoria", "").strip()
        tipo_id = self.request.GET.get("tipo", "").strip()

        if query:
            qs = qs.filter(nombre__icontains=query)
        if categoria_id.isdigit():
            qs = qs.filter(categoria_producto_id=int(categoria_id))
        if tipo_id.isdigit():
            qs = qs.filter(tipo_producto_id=int(tipo_id))

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fg = self.get_family_group()
        productos = context["productos"]

        stock_map = (
            {
                inv.producto_id: inv
                for inv in Inventario.objects.filter(
                    family_group=fg,
                    producto__in=productos,
                    is_active=True,
                )
            }
            if fg
            else {}
        )

        carrito = (
            _get_or_create_carrito_activo(fg, self.request.user) if fg else None
        )
        items_en_carrito = (
            {item.producto_id: item.cantidad for item in carrito.items.all()}
            if carrito
            else {}
        )

        filas = [
            {
                "producto": prod,
                "inventario": stock_map.get(prod.id),
                "cantidad_en_carrito": items_en_carrito.get(prod.id, 0),
            }
            for prod in productos
        ]

        context.update(
            {
                "grupo_familiar": fg,
                "filas": filas,
                "categorias": Categoria.objects.filter(is_active=True),
                "tipos": ProductoTipo.objects.filter(is_active=True),
                "carrito": carrito,
                "filtro_q": self.request.GET.get("q", "").strip(),
                "filtro_categoria": self.request.GET.get("categoria", "").strip(),
                "filtro_tipo": self.request.GET.get("tipo", "").strip(),
            }
        )
        return context


class ProductoCreateView(LoginRequiredMixin, FamilyGroupMixin, CreateView):
    """
    Crea un producto en el catálogo global (evitando duplicados por nombre y tipo)
    y lo vincula al Inventario privado del grupo familiar activo.
    """

    model = Producto
    template_name = "inventario/crear_producto.html"
    fields = ["nombre", "categoria_producto", "tipo_producto", "monto"]
    success_url = reverse_lazy("inventario:panel")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "grupo_familiar": self.get_family_group(),
                "categorias": Categoria.objects.filter(is_active=True),
                "tipos": ProductoTipo.objects.filter(is_active=True),
            }
        )
        return context

    def post(self, request, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:panel")

        nombre = request.POST.get("nombre", "").strip()
        categoria_id = request.POST.get("categoria_producto") or None
        tipo_id = request.POST.get("tipo_producto") or None

        if not nombre:
            messages.error(request, "El nombre del producto es obligatorio.")
            return self.get(request, *args, **kwargs)

        try:
            monto = max(0, int(request.POST.get("monto", "0") or 0))
            stock_inicial = max(0, int(request.POST.get("stock_inicial", "0") or 0))
            stock_minimo = max(0, int(request.POST.get("stock_minimo", "0") or 0))
        except (TypeError, ValueError):
            messages.error(request, "Revisa los valores numéricos de precio y stock.")
            return self.get(request, *args, **kwargs)

        try:
            with transaction.atomic():
                producto, creado = Producto.objects.get_or_create(
                    nombre__iexact=nombre,
                    tipo_producto_id=tipo_id,
                    defaults={
                        "nombre": nombre,
                        "monto": monto,
                        "categoria_producto_id": categoria_id,
                    },
                )
                if not creado and monto > 0 and producto.monto == 0:
                    producto.monto = monto
                    producto.save(update_fields=["monto", "updated_at"])

                inventario, inv_creado = Inventario.objects.get_or_create(
                    family_group=fg,
                    producto=producto,
                    defaults={
                        "cantidad": stock_inicial,
                        "stock_minimo": stock_minimo,
                    },
                )
                if not inv_creado and stock_minimo > 0:
                    inventario.stock_minimo = stock_minimo
                    inventario.save(update_fields=["stock_minimo", "updated_at"])

                if stock_inicial > 0 and inv_creado:
                    MovimientoInventario.objects.create(
                        inventario=inventario,
                        tipo=MovimientoInventario.TipoMovimiento.ENTRADA,
                        cantidad=stock_inicial,
                        motivo="Stock inicial al registrar producto",
                        usuario=request.user,
                    )

        except IntegrityError:
            messages.error(request, "No se pudo guardar el producto por un conflicto de datos.")
            return self.get(request, *args, **kwargs)

        if creado:
            messages.success(request, f"Producto '{producto.nombre}' agregado al catálogo.")
        else:
            messages.info(
                request,
                f"El producto '{producto.nombre}' ya existía en el catálogo; se vinculó a tu inventario.",
            )
        return redirect(self.success_url)


# =============================================================================
# CARRITO / LISTA DE COMPRAS
# =============================================================================


class CarritoDetalleView(LoginRequiredMixin, FamilyGroupMixin, ListView):
    model = CarritoItem
    template_name = "inventario/carrito.html"
    context_object_name = "items"

    def get_queryset(self):
        fg = self.get_family_group()
        if not fg:
            return CarritoItem.objects.none()
        self.carrito = _get_or_create_carrito_activo(fg, self.request.user)
        return (
            self.carrito.items.filter(is_active=True)
            .select_related("producto", "producto__categoria_producto")
            .order_by("comprado", "producto__nombre")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fg = self.get_family_group()
        carrito = getattr(self, "carrito", None)
        items = list(context["items"])

        stock_map = (
            {
                inv.producto_id: inv.cantidad
                for inv in Inventario.objects.filter(family_group=fg, is_active=True)
            }
            if fg
            else {}
        )

        items_con_stock = [
            {
                "item": item,
                "stock_actual": stock_map.get(item.producto_id, 0),
            }
            for item in items
        ]

        context.update(
            {
                "grupo_familiar": fg,
                "carrito": carrito,
                "items_con_stock": items_con_stock,
                "total_comprado": sum(i.subtotal for i in items if i.comprado),
                "total_pendiente": sum(i.subtotal for i in items if not i.comprado),
            }
        )
        return context


class CarritoAgregarProductoView(LoginRequiredMixin, FamilyGroupMixin, View):
    def post(self, request, producto_id, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:catalogo")

        producto = get_object_or_404(Producto, pk=producto_id, is_active=True)
        try:
            cantidad = max(1, int(request.POST.get("cantidad", "1")))
        except (TypeError, ValueError):
            cantidad = 1

        with transaction.atomic():
            carrito = _get_or_create_carrito_activo(fg, request.user)
            item, creado = CarritoItem.objects.get_or_create(
                carrito=carrito,
                producto=producto,
                defaults={
                    "cantidad": cantidad,
                    "precio_unitario": producto.monto,
                    "comprado": False,
                    "is_active": True,
                },
            )
            if not creado:
                if not item.is_active:
                    item.is_active = True
                    item.cantidad = cantidad
                    item.comprado = False
                else:
                    item.cantidad += cantidad
                item.save(update_fields=["cantidad", "comprado", "is_active", "updated_at"])

            carrito.recalcular_total()

        messages.success(request, f"'{producto.nombre}' añadido a tu lista de compras.")
        next_url = request.POST.get("next") or "inventario:catalogo"
        return redirect(next_url)


class CarritoActualizarCantidadView(LoginRequiredMixin, FamilyGroupMixin, View):
    def post(self, request, item_id, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:carrito")

        item = get_object_or_404(
            CarritoItem.objects.select_related("carrito", "producto"),
            pk=item_id,
            carrito__family_group=fg,
            carrito__estado=Carrito.EstadoCarrito.ACTIVO,
            is_active=True,
        )

        try:
            cantidad = int(request.POST.get("cantidad", "1"))
        except (TypeError, ValueError):
            messages.error(request, "Cantidad inválida.")
            return redirect("inventario:carrito")

        with transaction.atomic():
            if cantidad <= 0:
                item.delete()
                messages.info(request, f"'{item.producto.nombre}' quitado de la lista.")
            else:
                item.cantidad = cantidad
                item.save(update_fields=["cantidad", "updated_at"])
                messages.success(
                    request,
                    f"Cantidad de '{item.producto.nombre}' actualizada a {cantidad}.",
                )
            item.carrito.recalcular_total()

        return redirect("inventario:carrito")


class CarritoToggleCompradoView(LoginRequiredMixin, FamilyGroupMixin, View):
    def post(self, request, item_id, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:carrito")

        item = get_object_or_404(
            CarritoItem.objects.select_related("carrito"),
            pk=item_id,
            carrito__family_group=fg,
            carrito__estado=Carrito.EstadoCarrito.ACTIVO,
            is_active=True,
        )
        item.comprado = not item.comprado
        item.save(update_fields=["comprado", "updated_at"])
        return redirect("inventario:carrito")


class CarritoEliminarItemView(LoginRequiredMixin, FamilyGroupMixin, View):
    def post(self, request, item_id, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:carrito")

        item = get_object_or_404(
            CarritoItem.objects.select_related("carrito", "producto"),
            pk=item_id,
            carrito__family_group=fg,
            carrito__estado=Carrito.EstadoCarrito.ACTIVO,
        )

        with transaction.atomic():
            carrito = item.carrito
            nombre = item.producto.nombre
            item.delete()
            carrito.recalcular_total()

        messages.info(request, f"'{nombre}' eliminado de la lista de compras.")
        return redirect("inventario:carrito")


class CarritoDesdeBajoStockView(LoginRequiredMixin, FamilyGroupMixin, View):
    def post(self, request, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:carrito")

        bajos = Inventario.objects.filter(
            family_group=fg,
            is_active=True,
            cantidad__lte=F("stock_minimo"),
        ).select_related("producto")

        agregados = 0
        with transaction.atomic():
            carrito = _get_or_create_carrito_activo(fg, request.user)
            for inv in bajos:
                sugerida = max(1, (inv.stock_minimo - inv.cantidad) or 1)
                item, creado = CarritoItem.objects.get_or_create(
                    carrito=carrito,
                    producto=inv.producto,
                    defaults={
                        "cantidad": sugerida,
                        "precio_unitario": inv.producto.monto,
                        "comprado": False,
                        "is_active": True,
                    },
                )
                if creado:
                    agregados += 1
            carrito.recalcular_total()

        if agregados:
            messages.success(
                request,
                f"Se agregaron {agregados} productos con bajo stock a la lista.",
            )
        else:
            messages.info(request, "No había productos nuevos con bajo stock por agregar.")
        return redirect("inventario:carrito")


class CarritoCompletarCompraView(LoginRequiredMixin, FamilyGroupMixin, View):
    """
    Cierra la lista de compras como COMPLETADA, suma las cantidades al Inventario
    del grupo familiar y registra el movimiento de ENTRADA.
    """

    def post(self, request, *args, **kwargs):
        fg = self.get_family_group()
        if not fg:
            messages.error(request, "No posees un grupo familiar activo.")
            return redirect("inventario:carrito")

        with transaction.atomic():
            carrito = get_object_or_404(
                Carrito.objects.select_for_update(),
                family_group=fg,
                estado=Carrito.EstadoCarrito.ACTIVO,
                is_active=True,
            )
            items_activos = list(
                carrito.items.filter(is_active=True).select_related("producto")
            )
            if not items_activos:
                messages.warning(request, "Tu lista de compras está vacía.")
                return redirect("inventario:carrito")

            comprados = [i for i in items_activos if i.comprado]
            a_ingresar = comprados if comprados else items_activos

            for item in a_ingresar:
                inventario, _ = Inventario.objects.select_for_update().get_or_create(
                    family_group=fg,
                    producto=item.producto,
                    defaults={"cantidad": 0, "stock_minimo": 0},
                )
                inventario.cantidad += item.cantidad
                inventario.save(update_fields=["cantidad", "updated_at"])

                MovimientoInventario.objects.create(
                    inventario=inventario,
                    tipo=MovimientoInventario.TipoMovimiento.ENTRADA,
                    cantidad=item.cantidad,
                    motivo=f"Compra completada ({carrito.nombre} #{carrito.pk})",
                    usuario=request.user,
                )

            carrito.recalcular_total()
            carrito.estado = Carrito.EstadoCarrito.COMPLETADO
            carrito.save(update_fields=["estado", "updated_at"])

            Carrito.objects.create(
                family_group=fg,
                usuario=request.user,
                estado=Carrito.EstadoCarrito.ACTIVO,
            )

        messages.success(
            request,
            f"Compra registrada: se sumaron {len(a_ingresar)} productos al inventario de '{fg}'.",
        )
        return redirect("inventario:panel")