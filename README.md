# Agente administrador de correo institucional

Proyecto académico de agente de IA en Python 3.10+ para analizar correos, detectar spam, extraer fechas y registrar eventos.

## Arranque en 5 pasos

1. Crear un entorno: `python -m venv .venv`
2. Activarlo y instalar: `pip install -r requirements.txt`
3. Copiar `.env.example` a `.env` y completar solo las variables necesarias.
4. Mantener `CEREBRO=reglas` y `DRY_RUN=true` para la primera prueba.
5. Ejecutar: `python main.py --correo simulado --notificar consola --una-vez`

Modos adicionales:

```text
python main.py --correo simulado --notificar consola,telegram --cada 15
python tests/evaluar.py
```

## Variables principales

| Variable | Uso |
|---|---|
| CEREBRO | `reglas`, `api` u `ollama` |
| API_URL / API_KEY / API_MODEL | API compatible con OpenAI |
| DRY_RUN | `true` propone acciones; `false` las ejecuta |
| MAX_PASOS | Máximo de herramientas por correo |
| MAX_CORREOS_POR_CICLO | Correos revisados por ciclo |
| MAX_NOTIFICACIONES_POR_HORA | Límite de alertas urgentes |
| CONFIRMAR_SPAM | Solicitar confirmación antes de mover spam |
| VIP_REMITE / CONFIANZA_REMITE | Remitentes VIP y confiables |
| TELEGRAM_TOKEN / TELEGRAM_CHAT_ID | Bot y destino de Telegram |
| MS_CLIENT_ID / MS_TENANT | Preparación para Microsoft Graph |

## Arquitectura

```text
main.py -> agente.py -> cerebro.py
                 \-> herramientas.py -> proveedores/notificadores
                        \-> memoria.py (SQLite)
                        \-> calendario/ics.py
```

Los proveedores implementan `ProveedorCorreo`. El cerebro puede usar reglas, API compatible u Ollama. El contenido del correo se delimita como dato no confiable.

## Microsoft Graph

La integración Graph está prevista como adaptador opcional. Cuando se implemente, usará device code flow, `Mail.ReadWrite` y `Calendars.ReadWrite`, caché `token_cache.json` y consentimiento administrativo según las políticas universitarias. Ante fallo, vuelva a `--correo simulado`; el resto del agente no cambia.

## Importar calendario

Los eventos aparecen como archivos `.ics` en `datos/calendario/`. En Outlook, seleccione `Abrir calendario` o `Importar` y elija los archivos.

## Seguridad y datos

Solo se accede a datos necesarios. La API externa recibe contenido anonimizado (correo, teléfono y documento) y cuerpo recortado. `DRY_RUN=true` evita movimientos y envíos reales por defecto. Nunca se elimina correo definitivamente.

Para limpiar datos locales:

```text
rmdir /s /q datos
```

En PowerShell, ejecute desde la carpeta del proyecto. La carpeta `datos/` se recreará al usar el agente.

## Limitaciones

- El modo real de Outlook requiere Graph y consentimiento.
- Las fechas en español dependen de expresiones admitidas.
- La IA externa puede fallar; ante duda, el agente clasifica de forma conservadora.
- Telegram solo implementa `sendMessage`; `/estado` y `/resumen` requieren un futuro receptor de comandos.
