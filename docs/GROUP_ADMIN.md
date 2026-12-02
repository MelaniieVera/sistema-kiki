# Administración de Grupo Kiki

La cuenta maestra puede administrar las sucursales activas de Grupo Kiki, cambiar de sucursal en el catálogo, crear sucursales para negocios activos del grupo, y registrar usuarios seleccionando una sucursal y un rol operativo. El servidor valida ese alcance en cada solicitud. Las cuentas operativas heredan los permisos activos de su rol para la sucursal asignada.

## Activación local

Configura `KIKI_GROUP_ADMIN_USER_ID` en el entorno privado de FastAPI con el UUID de la cuenta activa `melaniie_vera`. Reinicia el backend e inicia sesión. La configuración usa el UUID para que un cambio de nombre de usuario no transfiera el acceso. Mantén una sola cuenta maestra configurada en esta versión. Quitar la variable deshabilita ese acceso.

La creación de sucursales usa el catálogo compartido del negocio. Las áreas de preparación y las presentaciones deben configurarse por sucursal. Un negocio sin categorías necesita configurarlas antes de crear productos. El formulario actual crea cuentas nuevas con una asignación inicial. Las asignaciones adicionales a una cuenta existente quedan pendientes.

Esta entrega no añade tablas ni requiere una migración. La próxima evolución del alcance de grupo puede usar asignaciones persistentes con auditoría.

## Permisos sobre productos

La cuenta maestra crea productos y presentaciones y modifica sus datos compartidos dentro del negocio. Una cuenta con permiso de edición por sucursal puede actualizar el precio, la disponibilidad y el área de preparación de las presentaciones asignadas a esa sucursal.
