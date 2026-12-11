from django.urls import path

from . import views

app_name = "inventario"

urlpatterns = [
    # Inventario privado del grupo familiar y movimientos
    path("", views.InventarioListView.as_view(), name="panel"),
    path(
        "stock/<int:inventario_id>/mover/",
        views.RegistrarMovimientoView.as_view(),
        name="registrar_movimiento",
    ),
    path(
        "stock/<int:inventario_id>/minimo/",
        views.ActualizarStockMinimoView.as_view(),
        name="actualizar_stock_minimo",
    ),
    
    # Catálogo global y creación de productos
    path("catalogo/", views.CatalogoProductoListView.as_view(), name="catalogo"),
    path("productos/nuevo/", views.ProductoCreateView.as_view(), name="crear_producto"),
    path(
        "productos/<int:pk>/editar/",
        views.ProductoUpdateView.as_view(),
        name="editar_producto",
    ),
    # Carrito / Lista de compras
    path("carrito/", views.CarritoDetalleView.as_view(), name="carrito"),
    path(
        "carrito/agregar/<int:producto_id>/",
        views.CarritoAgregarProductoView.as_view(),
        name="agregar_al_carrito",
    ),
    path(
        "carrito/item/<int:item_id>/cantidad/",
        views.CarritoActualizarCantidadView.as_view(),
        name="actualizar_cantidad_item",
    ),
    path(
        "carrito/item/<int:item_id>/toggle-comprado/",
        views.CarritoToggleCompradoView.as_view(),
        name="toggle_item_comprado",
    ),
    path(
        "carrito/item/<int:item_id>/eliminar/",
        views.CarritoEliminarItemView.as_view(),
        name="eliminar_item_carrito",
    ),
    path(
        "carrito/desde-bajo-stock/",
        views.CarritoDesdeBajoStockView.as_view(),
        name="agregar_bajo_stock_al_carrito",
    ),
    path(
        "carrito/completar/",
        views.CarritoCompletarCompraView.as_view(),
        name="completar_compra",
    ),
]