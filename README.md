# Subscription Manager

![dashboard subscription manager](./dashboard.png)

Aplicación web para gestionar suscripciones y pagos recurrentes, desarrollada con **Django 5.2** y **PostgreSQL 17**. Permite llevar el control de gastos en `COP`, visualizar próximas renovaciones y analizar el histórico de pagos por periodo y categoría.

## Funcionalidades principales

- **Dashboard (`/`)**: resumen de suscripciones activas, gasto mensual y anual estimado, gasto real filtrado por mes, trimestre o año, pagos pendientes, próximas renovaciones (30 días), gastos de los últimos 6 meses y desglose por categoría.
- **Suscripciones (`/subscriptions/`)**: creación, edición, eliminación, cambio de estado (activa, prueba gratuita, pausada, cancelada), frecuencias de facturación (semanal, mensual, trimestral, semestral, anual) e historial de precios.
- **Pagos (`/payments/`)**: registro y gestión de pagos asociados a cada suscripción (pagado, pendiente o fallido).
- **Categorías (`/admin/`)**: administración de categorías desde el panel de Django Admin.

## Tecnologías

- Python 3.13 / Django 5.2
- PostgreSQL 17
- `psycopg` 3
- `python-dotenv`
- Podman / Docker Compose

## Estructura del proyecto

```text
subscription-manager/
├── app/
│   ├── categories/       # Modelo y admin de categorías
│   ├── config/           # Configuración y URLs de Django
│   ├── dashboard/        # Vista principal y métricas
│   ├── payments/         # Gestión de pagos
│   ├── subscriptions/    # Gestión de suscripciones e historial de precios
│   ├── static/           # Archivos estáticos
│   ├── templates/        # Plantillas HTML
│   ├── Dockerfile
│   ├── manage.py
│   └── requirements.txt
├── compose.yaml
├── .env.example
└── README.md
```

## Despliegue local

### Requisitos

- **Podman** (con `podman compose`) o **Docker** (con `docker compose`).

> **Nota para usuarios de Docker:** [compose.yaml](compose.yaml) incluye `userns_mode: keep-id` y la etiqueta `:z` en el volumen (pensados para Podman sin privilegios y SELinux). Si utilizas Docker y da error con `userns_mode`, elimina o comenta esa línea.

### 1. Configurar variables de entorno

Copia el archivo de ejemplo a `.env` en la raíz del proyecto:

```bash
cp .env.example .env
```

Edita `.env` y define valores seguros para `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD`:

```env
# Django
DJANGO_SECRET_KEY=tu-clave-secreta
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# PostgreSQL
POSTGRES_DB=subscription_manager
POSTGRES_USER=subscription_user
POSTGRES_PASSWORD=tu-password-seguro
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

### 2. Levantar los servicios

Con Podman:

```bash
podman compose up --build
```

O con Docker:

```bash
docker compose up --build
```

Al iniciar, el contenedor `web` espera a que PostgreSQL esté listo, ejecuta automáticamente `python3 manage.py migrate` y arranca el servidor de desarrollo.

La aplicación quedará disponible en:

- Dashboard: <http://127.0.0.1:8000/>
- Suscripciones: <http://127.0.0.1:8000/subscriptions/>
- Pagos: <http://127.0.0.1:8000/payments/>
- Admin: <http://127.0.0.1:8000/admin/>

### 3. Crear un superusuario (opcional)

Para acceder a `/admin/` y gestionar categorías, ejecuta en otra terminal:

```bash
podman compose exec web python3 manage.py createsuperuser
```

*(Con Docker, reemplaza `podman` por `docker`.)*

## Comandos útiles

```bash
# Levantar en segundo plano
podman compose up -d

# Ver logs
podman compose logs -f

# Detener los contenedores
podman compose down

# Detener y eliminar también el volumen de la base de datos
podman compose down -v
```
