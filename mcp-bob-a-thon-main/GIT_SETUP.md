# Guía para Subir el Proyecto a Git

## 📋 Preparación del Proyecto

El proyecto ya está listo para subirse a Git. Los archivos sensibles están protegidos por `.gitignore`:

### ✅ Archivos que NO se subirán (protegidos):
- `.env` (credenciales)
- `.venv/` (entorno virtual)
- `__pycache__/` (cache de Python)
- `*.pyc`, `*.pyo` (archivos compilados)
- `.vscode/` (configuración del IDE)

### ✅ Archivos que SÍ se subirán:
- Todo el código fuente (`*.py`)
- `.env.example` (plantilla sin credenciales)
- `requirements.txt` (dependencias)
- `README.md` (documentación)
- Configuraciones de ejemplo
- Documentación en `.bob/`

## 🚀 Comandos para Subir al Repositorio

### Opción 1: Nuevo Repositorio en GitHub

```bash
# 1. Navegar al directorio del proyecto
cd mcp_server

# 2. Inicializar Git (si no está inicializado)
git init

# 3. Agregar todos los archivos (respetando .gitignore)
git add .

# 4. Verificar qué archivos se van a subir
git status

# 5. Hacer el primer commit
git commit -m "Phase 2: Complete MCP server implementation with Supabase and Astra DB"

# 6. Crear repositorio en GitHub y conectarlo
# Reemplaza 'tu-usuario' y 'nombre-repo' con tus datos
git remote add origin https://github.com/tu-usuario/nombre-repo.git

# 7. Subir al repositorio
git branch -M main
git push -u origin main
```

### Opción 2: Repositorio Existente

```bash
# 1. Navegar al directorio del proyecto
cd mcp_server

# 2. Inicializar Git (si no está inicializado)
git init

# 3. Conectar con repositorio existente
git remote add origin https://github.com/tu-usuario/nombre-repo.git

# 4. Agregar archivos
git add .

# 5. Verificar archivos a subir
git status

# 6. Commit
git commit -m "Phase 2: Complete MCP server implementation"

# 7. Pull primero si el repo tiene contenido
git pull origin main --allow-unrelated-histories

# 8. Push
git push -u origin main
```

## 🔍 Verificación Antes de Subir

### 1. Verificar que .env NO se suba:

```bash
git status
```

**Debe mostrar**: `.env` en "Untracked files" o no aparecer

### 2. Verificar archivos que se van a subir:

```bash
git add .
git status
```

**Debe incluir**:
- `server.py`, `settings.py`
- Carpetas: `clients/`, `services/`, `tools/`, `schemas/`, `utils/`
- `.env.example` (SÍ)
- `requirements.txt`
- `README.md`

**NO debe incluir**:
- `.env` (credenciales reales)
- `.venv/` (entorno virtual)
- `__pycache__/`

### 3. Verificar .gitignore:

```bash
cat .gitignore
```

Debe contener al menos:
```
.env
.venv/
__pycache__/
*.py[cod]
```

## 📝 Mensajes de Commit Recomendados

```bash
# Primer commit
git commit -m "Phase 2: Complete MCP server implementation with Supabase and Astra DB"

# Commits adicionales
git commit -m "docs: Update README with Phase 2 features"
git commit -m "feat: Add vector search with chunk ordering"
git commit -m "fix: Improve error handling in defects service"
git commit -m "refactor: Enhance report service with executive summary"
```

## 🔐 Seguridad - IMPORTANTE

### ⚠️ Si accidentalmente subiste .env:

```bash
# 1. Remover del historial
git rm --cached .env

# 2. Commit
git commit -m "Remove .env from repository"

# 3. Push
git push origin main

# 4. IMPORTANTE: Rotar todas las credenciales
# - Regenerar SUPABASE_SERVICE_ROLE_KEY
# - Regenerar ASTRA_DB_APPLICATION_TOKEN
```

### ✅ Verificar que .env está en .gitignore:

```bash
grep -q "^\.env$" .gitignore && echo "✓ .env está protegido" || echo "✗ AGREGAR .env a .gitignore"
```

## 📦 Estructura Final del Repositorio

```
tu-repo/
├── .gitignore              ✅ Subir
├── README.md               ✅ Subir
├── requirements.txt        ✅ Subir
├── .env.example           ✅ Subir (plantilla)
├── .env                   ❌ NO subir (protegido)
├── server.py              ✅ Subir
├── settings.py            ✅ Subir
├── clients/               ✅ Subir
├── services/              ✅ Subir
├── tools/                 ✅ Subir
├── schemas/               ✅ Subir
├── utils/                 ✅ Subir
├── config/                ✅ Subir
├── scripts/               ✅ Subir
├── docs/                  ✅ Subir
├── .bob/                  ✅ Subir (documentación)
└── .venv/                 ❌ NO subir (protegido)
```

## 🎯 Checklist Final

Antes de hacer `git push`:

- [ ] `.env` NO está en `git status`
- [ ] `.env.example` SÍ está en `git status`
- [ ] `.gitignore` incluye `.env` y `.venv/`
- [ ] `requirements.txt` está actualizado
- [ ] `README.md` está completo
- [ ] Todas las credenciales están en `.env` (no en código)
- [ ] El proyecto funciona localmente

## 🔄 Comandos Útiles Post-Setup

```bash
# Ver estado
git status

# Ver historial
git log --oneline

# Ver archivos ignorados
git status --ignored

# Crear nueva rama
git checkout -b feature/nueva-funcionalidad

# Actualizar desde remoto
git pull origin main

# Subir cambios
git add .
git commit -m "descripción del cambio"
git push origin main
```

## 📞 Soporte

Si tienes problemas:

1. Verifica que `.env` esté en `.gitignore`
2. Usa `git status` para ver qué se va a subir
3. Usa `git diff` para ver cambios antes de commit
4. Si subiste credenciales por error, rótalas inmediatamente

---

**Nota**: Este proyecto usa Python 3.10+ y requiere configuración de Supabase y Astra DB.