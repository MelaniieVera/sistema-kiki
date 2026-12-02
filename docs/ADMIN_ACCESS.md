# Acceso al catálogo de Santa Rosa

El panel usa usuarios existentes y permisos otorgados mediante roles por sucursal. `catalog.view` permite consultar el catálogo. `catalog.manage`, junto con `catalog.view`, habilita el alta y la edición. FastAPI valida ambos permisos y comprueba el estado del usuario, la asignación y la sucursal en cada solicitud.

## Preparación local

1. En una copia de trabajo nueva, prepara las dependencias con el entorno de Python 3.9 del proyecto y `npm ci` en `frontend`. Proporciona al backend la configuración local de PostgreSQL mediante variables de entorno o un archivo `.env` local.
2. Revisa y aplica el seed idempotente `database/seeds/002_rbac.sql` a la base local autorizada. El rol `administrator` recibe ambos permisos.
3. Asegúrate de contar con un usuario activo y una asignación activa a Kiki Sushi · Santa Rosa. Al aprovisionar el usuario, usa `app.api.v1.catalog_access.hash_password` en un proceso local que solicite la contraseña sin mostrarla. Guarda solo el hash en `users.password_hash`.
4. Para pruebas por HTTP en tu Mac, inicia FastAPI con `KIKI_LOCAL_HTTP=1` y limita su escucha a `127.0.0.1`. Inicia el frontend con `npm run dev -- --hostname localhost` y abre [el catálogo](http://localhost:3000/admin/productos). La cookie de sesión requiere HTTPS con la configuración predeterminada.

Las sesiones duran hasta ocho horas. Cerrar sesión revoca el identificador en FastAPI. La primera entrega conserva sesiones y límite de intentos en un único proceso FastAPI. Las sesiones caducan al reiniciar ese proceso. Para despliegues con varios procesos se necesita almacenamiento compartido de sesiones y límites.

## Crear la primera cuenta y registrar al equipo

Desde `backend`, con PostgreSQL configurado y los permisos cargados, ejecuta el alta en una terminal interactiva. Sustituye el nombre y apellido si lo necesitas. Escribe la contraseña directamente en los dos avisos ocultos.

```sh
python -m scripts.create_local_admin melaniie_vera Melanie Vera
```

Tras iniciar sesión, abre «Registrar usuario» en el menú del catálogo. El formulario asigna un rol operativo activo en Santa Rosa. Solo una sesión con `user.manage` puede enviar el alta. Crear una cuenta y asignar su rol es una sola transacción. Los roles operativos mantienen sus permisos actuales. Acceder al catálogo requiere también `catalog.view`.

La contraseña se guarda como un hash PBKDF2 con sal aleatoria. La página pide confirmación antes de enviarla.
