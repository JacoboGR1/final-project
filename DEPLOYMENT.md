# 🚀 Guía de Despliegue Rápido en Vercel

## ✅ Checklist Pre-Despliegue

Tu proyecto ya tiene todo lo necesario - **NO NECESITAS CAMBIAR NADA EN EL CÓDIGO**:
- ✅ `vercel.json` - Configuración de rutas
- ✅ `requirements.txt` - Dependencias Python
- ✅ `.vercelignore` - Archivos a excluir
- ✅ `__init__.py` - Package marker
- ✅ `.env.example` - Template de variables
- ✅ `main.py` - Ya expone `app` correctamente para Vercel

## 📦 Paso 1: Instalar Vercel CLI

```bash
npm i -g vercel
```

## 🔐 Paso 2: Configurar Variables de Entorno

Antes de desplegar, prepara estas variables (las configurarás en Vercel):

### Variables Obligatorias

```bash
SUPABASE_URL=https://hnnezpiovsxrosyxdsci.supabase.co
SUPABASE_SERVICE_ROLE_KEY=tu_service_role_key_aqui
WXO_SERVICE_INSTANCE_URL=https://api.au-syd.watson-orchestrate.cloud.ibm.com/instances/15bf7963-7a94-43d7-972f-8fec930f5875
WXO_API_KEY=tu_watson_api_key_aqui
WXO_CONSULTANT_AGENT_ID=f560d62d-9285-46bd-8c65-3330f5523174
APP_SECRET_KEY=genera_un_string_aleatorio_seguro_aqui
```

### Variables Opcionales

```bash
SUPABASE_TICKETS_TABLE=tickets_historial
WXO_EXECUTIVE_AGENT_ID=68457dc4-107b-4e4a-b388-62a360520486
WXO_CHATBOT_AGENT_ID=
APP_PASSWORD=123
APP_ADMIN_USERS=admin,gerencia
APP_USE_LOCAL_FALLBACK=true
```

## 🚀 Paso 3: Desplegar

### Opción A: Despliegue Interactivo (Recomendado para primera vez)

```bash
cd prototype_final/hackathon-app
vercel
```

Sigue las instrucciones:
1. **Set up and deploy?** → Yes
2. **Which scope?** → Selecciona tu cuenta
3. **Link to existing project?** → No (primera vez)
4. **Project name?** → ticket-intelligence-platform (o el que prefieras)
5. **Directory?** → ./ (presiona Enter)
6. **Override settings?** → No

### Opción B: Despliegue Directo

```bash
cd prototype_final/hackathon-app
vercel --prod
```

## ⚙️ Paso 4: Configurar Variables en Vercel Dashboard

1. Ve a https://vercel.com/dashboard
2. Selecciona tu proyecto
3. Ve a **Settings** → **Environment Variables**
4. Agrega cada variable:
   - Name: `SUPABASE_URL`
   - Value: `https://hnnezpiovsxrosyxdsci.supabase.co`
   - Environment: Production, Preview, Development (marca todos)
   - Click **Save**
5. Repite para todas las variables obligatorias

## 🔄 Paso 5: Re-desplegar con Variables

Después de agregar las variables, re-despliega:

```bash
vercel --prod
```

## ✅ Paso 6: Verificar Despliegue

Tu app estará disponible en: `https://tu-proyecto.vercel.app`

Verifica:
1. **Landing page**: `https://tu-proyecto.vercel.app/`
2. **Health check**: `https://tu-proyecto.vercel.app/healthz`
3. **Login**: `https://tu-proyecto.vercel.app/login`

## 🐛 Troubleshooting

### Error: "Module not found"

```bash
# Verifica que requirements.txt esté completo
cat requirements.txt

# Si falta algo, agrégalo y re-despliega
vercel --prod
```

### Error: "Environment variable not set"

```bash
# Lista las variables configuradas
vercel env ls

# Agrega la variable faltante
vercel env add VARIABLE_NAME
```

### Error: "Build failed"

```bash
# Revisa los logs
vercel logs

# Prueba localmente primero
uvicorn main:app --reload --port 8000
```

### Error: "Static files not found"

Verifica que `vercel.json` tenga:
```json
{
  "routes": [
    { "src": "/static/(.*)", "dest": "/static/$1" },
    { "src": "/(.*)", "dest": "main.py" }
  ]
}
```

## 🔒 Seguridad

### Generar APP_SECRET_KEY seguro

```python
# En Python
import secrets
print(secrets.token_urlsafe(32))
```

O en bash:
```bash
openssl rand -base64 32
```

### Rotar Credenciales

Si necesitas cambiar credenciales:
```bash
vercel env rm VARIABLE_NAME
vercel env add VARIABLE_NAME
vercel --prod
```

## 📊 Monitoreo

### Ver Logs en Tiempo Real

```bash
vercel logs --follow
```

### Ver Logs de una Función Específica

```bash
vercel logs main.py
```

## 🔄 Actualizaciones

Para actualizar el código:

```bash
# 1. Haz tus cambios
git add .
git commit -m "Update: descripción"

# 2. Despliega
vercel --prod

# O si tienes Git conectado, solo push:
git push origin main
# Vercel auto-desplegará
```

## 🌐 Dominio Personalizado

1. Ve a **Settings** → **Domains**
2. Click **Add Domain**
3. Ingresa tu dominio: `tickets.tuempresa.com`
4. Sigue las instrucciones para configurar DNS

## 📈 Optimizaciones

### Habilitar Edge Functions (Opcional)

En `vercel.json`:
```json
{
  "functions": {
    "main.py": {
      "memory": 1024,
      "maxDuration": 10
    }
  }
}
```

### Configurar Regiones

```json
{
  "regions": ["iad1", "sfo1"]
}
```

## 🎯 Comandos Útiles

```bash
# Ver información del proyecto
vercel inspect

# Ver dominios
vercel domains ls

# Ver deployments
vercel ls

# Rollback a versión anterior
vercel rollback [deployment-url]

# Eliminar deployment
vercel rm [deployment-url]
```

## 📞 Soporte

Si tienes problemas:
1. Revisa los logs: `vercel logs`
2. Verifica variables: `vercel env ls`
3. Prueba localmente: `uvicorn main:app --reload`
4. Consulta docs: https://vercel.com/docs

## ✨ Tips Pro

1. **Preview Deployments**: Cada push a una rama crea un preview
2. **Environment Branches**: Configura diferentes variables por rama
3. **Analytics**: Habilita Vercel Analytics en el dashboard
4. **Speed Insights**: Monitorea performance en tiempo real

---

**¡Listo para competir! 🏆**

Tu aplicación estará disponible globalmente en segundos con:
- ✅ HTTPS automático
- ✅ CDN global
- ✅ Auto-scaling
- ✅ Zero-downtime deployments