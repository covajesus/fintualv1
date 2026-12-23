# Guía de instalación y uso

Guía práctica, en español, para instalar, configurar y usar el proyecto **Portfolio Rebalancer**
(solución al desafío de Fintual). Para el diseño técnico, las decisiones y el algoritmo, ver el
[README principal](README.md).

## Índice

1. [Qué incluye el proyecto](#1-qué-incluye-el-proyecto)
2. [Requisitos](#2-requisitos)
3. [Instalación](#3-instalación)
4. [Base de datos MySQL](#4-base-de-datos-mysql)
5. [Variables de entorno y claves](#5-variables-de-entorno-y-claves)
6. [Levantar la aplicación](#6-levantar-la-aplicación)
7. [Cómo usar la aplicación](#7-cómo-usar-la-aplicación)
8. [Usar la API directamente](#8-usar-la-api-directamente)
9. [Ejecutar las pruebas](#9-ejecutar-las-pruebas)
10. [Dónde está cada cosa](#10-dónde-está-cada-cosa)
11. [Conversaciones con LLM](#11-conversaciones-con-llm)
12. [Problemas comunes](#12-problemas-comunes)

---

## 1. Qué incluye el proyecto

| Parte | Tecnología | Carpeta |
|---|---|---|
| Lógica de rebalanceo (dominio puro) | Python 3.12+ | `backend/app/domain/` |
| API REST | FastAPI | `backend/app/api/` |
| Persistencia | MySQL 8 + SQLAlchemy + Alembic | `backend/app/infrastructure/`, `backend/alembic/` |
| Interfaz web | Vue 3 + TypeScript + Pinia | `frontend/` |
| Pruebas | pytest, Hypothesis, Vitest, Playwright | `backend/tests/`, `frontend/tests/` |

No se usa Docker: todo corre localmente.

## 2. Requisitos

- **Python 3.12 o superior** (probado con 3.13).
- **Node.js 22 o superior** (probado con 25).
- **MySQL 8** (probado con 8.4.3). Es opcional: la app también puede correr en memoria.
- Git.

Verifica las versiones:

```powershell
python --version
node --version
```

## 3. Instalación

Clona el repositorio y entra en la carpeta:

```powershell
git clone <URL-del-repositorio>
cd proyecto_fintual
```

### Windows (PowerShell)

```powershell
./scripts/tasks.ps1 setup
```

Si PowerShell bloquea el script, ejecútalo así:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/tasks.ps1 setup
```

### Linux / macOS

```bash
make setup
```

`setup` hace lo siguiente:

1. Crea el entorno virtual `backend/.venv`.
2. Instala el backend y sus dependencias de desarrollo (`pip install -e ".[dev]"`).
3. Instala las dependencias del frontend (`npm ci`).
4. Descarga Chromium para las pruebas de Playwright.

<details>
<summary>Instalación manual (sin scripts)</summary>

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"   # Linux/macOS: .venv/bin/python
cd ..\frontend
npm ci
npx playwright install chromium
```

</details>

## 4. Base de datos MySQL

### 4.1 Qué tablas existen

El esquema se crea con migraciones de **Alembic** (versionadas en
`backend/alembic/versions/0001_initial_schema.py`). Hay tres tablas de negocio:

| Tabla | Contenido | Detalles clave |
|---|---|---|
| `portfolios` | Portafolio: nombre, moneda, modo de acciones, efectivo | `cash DECIMAL(18,2) >= 0`; moneda `USD`/`EUR`/`GBP`; modo `FRACTIONAL`/`WHOLE` |
| `portfolio_holdings` | Posiciones (acciones que tiene el portafolio) | `quantity DECIMAL(20,8) > 0`; un símbolo por portafolio |
| `portfolio_allocations` | Asignación objetivo (p. ej. 40% META / 60% AAPL) | `percentage DECIMAL(9,4)` entre 0 y 100; un símbolo por portafolio |

Además, Alembic crea `alembic_version`, que registra qué migración está aplicada.

Todas usan InnoDB y `utf8mb4`, con borrado en cascada desde `portfolios` y fechas de auditoría
`created_at` / `updated_at` en UTC. El SQL completo también está en
[`docs/database/schema.sql`](docs/database/schema.sql) para revisarlo o crear el esquema sin Python.

### 4.2 Crear las bases de datos y el usuario

El script [`scripts/setup-mysql.sql`](scripts/setup-mysql.sql) crea:

- `portfolio_rebalancer`: base principal de la aplicación.
- `portfolio_rebalancer_test`: base aislada para pruebas (se borra y recrea en cada ejecución).
- El usuario `portfolio` con permisos solo sobre esas dos bases.

Ejecútalo con un usuario administrador de MySQL:

```powershell
# root sin contraseña (instalación local típica)
mysql -u root < scripts/setup-mysql.sql

# root con contraseña
mysql -u root -p < scripts/setup-mysql.sql
```

En PowerShell, la redirección `<` no funciona; usa:

```powershell
Get-Content scripts/setup-mysql.sql | mysql -u root
```

Si el comando `mysql` no está en el PATH, abre el archivo en MySQL Workbench (u otro cliente) y
ejecútalo, o agrega al PATH la carpeta `bin` de tu instalación de MySQL.

### 4.3 Crear las tablas

```powershell
./scripts/tasks.ps1 migrate      # Linux/macOS: make migrate
```

Esto ejecuta `alembic upgrade head` sobre `portfolio_rebalancer`. `./scripts/tasks.ps1 up` también
lo ejecuta automáticamente antes de levantar la app.

## 5. Variables de entorno y claves

El backend lee su configuración desde variables de entorno o desde el archivo `backend/.env`.
Crea tu archivo a partir del ejemplo:

```powershell
Copy-Item backend/.env.example backend/.env
```

| Variable | Valor por defecto | Para qué sirve |
|---|---|---|
| `PERSISTENCE_BACKEND` | `mysql` | `mysql` o `memory` (sin base de datos; los datos se pierden al reiniciar) |
| `DATABASE_URL` | `mysql+pymysql://portfolio:portfolio@127.0.0.1:3306/portfolio_rebalancer?charset=utf8mb4` | Conexión a la base principal |
| `TEST_DATABASE_URL` | igual, pero con `portfolio_rebalancer_test` | Base usada por las pruebas |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes permitidos para el frontend |
| `LOG_LEVEL` | `INFO` | Nivel de logs |
| `PRICE_PROVIDER` | `in_memory` | `in_memory` (precios demo fijos) o `market_data` (adaptador HTTP) |
| `MARKET_DATA_URL` / `MARKET_DATA_API_KEY` | vacío | Solo si usas `market_data` |
| `PRICE_MAX_AGE_MINUTES` | `15` | Antigüedad máxima de un precio antes de considerarlo vencido |
| `MIN_TRADE_AMOUNT` | `1.00` | Monto mínimo para generar una orden |
| `DRIFT_TOLERANCE_PCT` | `0` | Tolerancia de desvío (puntos porcentuales) |
| `ZERO_PRICE_POLICY` | `PROPORTIONAL` | Qué hacer con acciones a precio 0: `PROPORTIONAL` o `KEEP_AS_CASH` |

El frontend usa `frontend/.env` (ver `frontend/.env.example`):

| Variable | Valor por defecto | Para qué sirve |
|---|---|---|
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | URL de la API |

### Sobre las claves

- El usuario y la contraseña `portfolio` / `portfolio` son **credenciales de desarrollo local**,
  no secretos reales. Cámbialas en `scripts/setup-mysql.sql` y en tu `.env` si la base es accesible
  desde otra máquina.
- `.env` está en `.gitignore`: **nunca se sube al repositorio**. Solo se versionan los
  `.env.example`.
- El repositorio no contiene claves de APIs, tokens ni contraseñas reales.
- Los precios demo no requieren ninguna API key.

## 6. Levantar la aplicación

### Opción A: con MySQL

```powershell
./scripts/tasks.ps1 up           # Linux/macOS: make up
```

### Opción B: sin base de datos (en memoria)

```powershell
./scripts/tasks.ps1 up-memory    # Linux/macOS: make up-memory
```

En Windows se abren dos ventanas de PowerShell, una con la API y otra con el frontend. Ciérralas
(o usa `Ctrl+C`) para detenerlas.

| Servicio | URL |
|---|---|
| Aplicación web | <http://localhost:5173> |
| API | <http://127.0.0.1:8000> |
| Documentación interactiva de la API (Swagger) | <http://127.0.0.1:8000/docs> |
| Estado de la API | <http://127.0.0.1:8000/health> |

<details>
<summary>Levantar manualmente (dos terminales)</summary>

```powershell
# Terminal 1: API
cd backend
.venv\Scripts\alembic.exe upgrade head
.venv\Scripts\uvicorn.exe app.api.main:app --reload --port 8000

# Terminal 2: frontend
cd frontend
npm run dev
```

</details>

## 7. Cómo usar la aplicación

Precios demo disponibles: `AAPL` $200, `META` $350, `MSFT` $400, `GOOGL` $150, `NVDA` $120,
`TSLA` $250.

1. **Crear un portafolio.** En la página inicial ingresa un nombre, elige la moneda (USD) y el modo:
   - *Acciones fraccionarias*: compra la cantidad exacta, por ejemplo 1,14285714 acciones.
   - *Acciones enteras*: solo acciones completas; puede quedar efectivo sin invertir.
2. **Definir la asignación objetivo.** Por ejemplo `META` 40% y `AAPL` 60%. El total se valida en
   vivo y el botón "Guardar asignación" se deshabilita si la suma no es 100%.
3. **Hacer el primer depósito**, por ejemplo $1.000.
4. **(Opcional) Cargar posiciones existentes** en "Cargar posición (demo)" para simular acciones que
   ya tienes.
5. **Calcular el rebalanceo.** Elige el modo:
   - *Completo (compra y vende)*: deja el portafolio exactamente en la asignación objetivo.
   - *Solo invertir*: nunca vende; reparte el dinero disponible entre las acciones con menos peso.

   Puedes indicar dinero nuevo a invertir en el mismo cálculo.
6. **Revisar el plan.** Las compras se muestran en verde, las ventas en rojo y los avisos en ámbar.
   Al final se muestra el efectivo que queda sin invertir.

Ejemplo esperado (fraccionario, $1.000, 40/60): **comprar 1,14285714 META por $400** y
**comprar 3 AAPL por $600**. En modo de acciones enteras: comprar 1 META ($350) y 3 AAPL ($600),
con $50 sin invertir.

> El plan es una **recomendación**: la aplicación no ejecuta órdenes reales en un broker.

## 8. Usar la API directamente

Los montos se envían y reciben como **strings** para no perder precisión.

```powershell
# Crear portafolio
$p = Invoke-RestMethod -Method Post http://127.0.0.1:8000/portfolios `
  -ContentType 'application/json' `
  -Body '{"name":"Mi portafolio","currency":"USD","share_mode":"FRACTIONAL"}'

# Asignación 40/60
Invoke-RestMethod -Method Put "http://127.0.0.1:8000/portfolios/$($p.id)/allocation" `
  -ContentType 'application/json' `
  -Body '{"allocations":[{"symbol":"META","percentage":"40"},{"symbol":"AAPL","percentage":"60"}]}'

# Depósito
Invoke-RestMethod -Method Post "http://127.0.0.1:8000/portfolios/$($p.id)/deposits" `
  -ContentType 'application/json' -Body '{"amount":"1000","currency":"USD"}'

# Calcular rebalanceo
Invoke-RestMethod -Method Post "http://127.0.0.1:8000/portfolios/$($p.id)/rebalances/calculate" `
  -ContentType 'application/json' -Body '{"mode":"FULL"}'
```

Los errores siempre tienen la forma `{"error": {"code": "...", "message": "..."}}`. La lista
completa de endpoints está en el [README](README.md#api) y en `/docs`.

## 9. Ejecutar las pruebas

```powershell
./scripts/tasks.ps1 test         # todo: backend, frontend y E2E
./scripts/tasks.ps1 lint         # ruff, ESLint, Prettier
./scripts/tasks.ps1 typecheck    # mypy estricto y vue-tsc
```

| Comando | Qué ejecuta |
|---|---|
| `test-backend` | Pruebas unitarias, de propiedades, de integración y E2E del backend, más el umbral de cobertura del dominio (≥ 95%) |
| `test-frontend` | Pruebas unitarias y de componentes (Vitest) |
| `e2e` | Flujos completos en el navegador (Playwright) |

- Las pruebas de MySQL usan **solo** `portfolio_rebalancer_test`; nunca tocan la base principal.
  Si MySQL no está disponible, se saltan con un mensaje explícito.
- Playwright levanta su propio backend en memoria (puerto 8001) y su propio frontend (puerto 5174).
  Detén cualquier `npm run dev` antes de ejecutarlo.

Últimos resultados locales: backend 231 pruebas aprobadas (incluidas las 24 de MySQL), cobertura
del dominio 98,59%; frontend 52 pruebas unitarias y 4 E2E aprobadas.

## 10. Dónde está cada cosa

| Busco… | Ubicación |
|---|---|
| La solución al desafío (`Portfolio.rebalance`) | [`backend/app/domain/portfolio.py`](backend/app/domain/portfolio.py) |
| Reglas de precios cero, acciones enteras y fraccionarias | [`backend/app/domain/policies.py`](backend/app/domain/policies.py) |
| Configuración del rebalanceo | [`backend/app/domain/rebalance_config.py`](backend/app/domain/rebalance_config.py) |
| Endpoints de la API | [`backend/app/api/routes/`](backend/app/api/routes/) |
| Tablas (modelos y migraciones) | [`backend/app/infrastructure/persistence/models.py`](backend/app/infrastructure/persistence/models.py), [`backend/alembic/versions/`](backend/alembic/versions/) |
| SQL del esquema | [`docs/database/schema.sql`](docs/database/schema.sql) |
| Creación de bases y usuario | [`scripts/setup-mysql.sql`](scripts/setup-mysql.sql) |
| Pantallas del frontend | [`frontend/src/views/`](frontend/src/views/) |
| Pruebas del dominio | [`backend/tests/unit/domain/`](backend/tests/unit/domain/) |
| Pruebas E2E del navegador | [`frontend/tests/e2e/`](frontend/tests/e2e/) |
| Integración continua | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |
| Decisiones, algoritmo y limitaciones | [`README.md`](README.md) |
| Conversaciones con LLM | [`docs/llm-conversations/`](docs/llm-conversations/README.md) |

## 11. Conversaciones con LLM

El desafío exige compartir las conversaciones con LLM. Están en
[`docs/llm-conversations/`](docs/llm-conversations/README.md), en orden cronológico:

1. [Planteamiento del desafío y primera especificación](docs/llm-conversations/01-initial-challenge-and-spec.md)
2. [Especificación de la arquitectura en Python](docs/llm-conversations/02-python-architecture-spec.md)
3. [Ingeniería del prompt y casos borde financieros](docs/llm-conversations/03-prompt-engineering-and-edge-cases.md)
4. [Implementación y verificación](docs/llm-conversations/04-implementation-and-verification.md)

Se exportaron con [`scripts/export_llm_conversations.py`](scripts/export_llm_conversations.py), que
quita etiquetas internas del editor y rutas locales.

## 12. Problemas comunes

| Síntoma | Causa | Solución |
|---|---|---|
| `mysql` no se reconoce como comando | El cliente de MySQL no está en el PATH | Usa MySQL Workbench o agrega `C:\Program Files\MySQL\MySQL Server 8.x\bin` al PATH |
| `Access denied for user 'portfolio'` | No se ejecutó `setup-mysql.sql` o la contraseña cambió | Ejecuta el paso 4.2 y revisa `DATABASE_URL` |
| Las pruebas de MySQL aparecen como *skipped* | La base de pruebas no es accesible | Revisa `TEST_DATABASE_URL` y que MySQL esté corriendo |
| `Table 'portfolios' doesn't exist` | No se aplicaron las migraciones | `./scripts/tasks.ps1 migrate` |
| Playwright: "Found another Vite dev process" | Hay un `npm run dev` abierto | Ciérralo y vuelve a ejecutar `e2e` |
| Error de CORS en el navegador | El frontend corre en otro origen | Agrega ese origen a `CORS_ORIGINS` |
| `STALE_PRICE` o `PRICE_UNAVAILABLE` (409) | Precio vencido o símbolo sin precio | Usa símbolos de la lista demo o ajusta `PRICE_MAX_AGE_MINUTES` |
| PowerShell no ejecuta `tasks.ps1` | Política de ejecución | `powershell -ExecutionPolicy Bypass -File scripts/tasks.ps1 <tarea>` |
