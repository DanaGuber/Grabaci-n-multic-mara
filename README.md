# Grabación simultánea con múltiples cámaras

Grabación simultánea de **3 webcams USB** en tiempo real usando threading, diseñada para funcionar en Windows con un hub USB de baja calidad. Cada cámara corre en su propio hilo para evitar bloqueos, y los videos se guardan como archivos `.mp4` independientes por cámara.

Incluye un script auxiliar para detectar e identificar cada cámara antes de configurar el grabador principal.

---

## Preview

![Vista previa 2×2 de las 3 cámaras](docs/images/demo_preview.jpg)

---

## Estructura

```text
grabacion-multicamara/
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── grabacion_multicamara.py   # Script principal de grabación
└── detectar_camaras.py        # Auxiliar para identificar cada cámara
```

---

## Requisitos

- Windows 10/11
- Python 3.8+
- `opencv-python`
- `numpy`

Instalar dependencias:

```bash
pip install -r requirements.txt
```

---

## Antes de grabar: identificar las cámaras

En Windows, el orden en que se asignan los índices de cámara no es predecible y puede cambiar entre reinicios. Ejecutá primero:

```bash
python detectar_camaras.py
```

El script abrirá cada índice durante 3 segundos con una etiqueta en pantalla (`indice 0`, `indice 1`, etc.). Mirá qué cámara física se muestra en cada uno y anotá el orden.

Luego editá `CAM_INDICES` en `grabacion_multicamara.py`:

```python
CAM_INDICES = [1, 2, 3]   # ajustar según tu orden físico (izquierda, centro, derecha)
```

---

## Cómo usar

```bash
python grabacion_multicamara.py
```

### Controles

| Tecla | Acción |
|-------|--------|
| `ESPACIO` | Iniciar / detener grabación |
| `ESC` | Salir del programa |

### Salida

Los videos se guardan en la carpeta `grabaciones/` con el siguiente formato:

```
video001_20261231_143000_cam0.mp4
video001_20261231_143000_cam1.mp4
video001_20261231_143000_cam2.mp4
```

Un archivo por cámara por cada sesión de grabación.

---

## Hardware probado

- **Notebook:** Lenovo IdeaPad Slim (i5-1235U), Windows 11 Pro
- **Cámaras:** 3× Logitech C922 Pro (1 directa a la notebook + 2 por hub USB)

---

## Notas sobre el hub USB

Cuando varias cámaras comparten un hub barato, pueden fallar al iniciarse o quedar con imagen congelada. El script ya incluye mitigaciones:

- Se abren las cámaras **una por una**, con un pequeño delay entre cada una (`STARTUP_DELAY`).
- Se usa el backend `CAP_DSHOW` (clave en Windows para evitar que MSMF se cuelgue).
- Se fuerza el códec **MJPG** para reducir el ancho de banda USB.
- El buffer se mantiene en **1 frame** para no acumular frames viejos.

Si seguís teniendo problemas, bajá la resolución o el FPS:

```python
WIDTH, HEIGHT = 640, 480
FPS = 15
```

---

## Licencia

[MIT](LICENSE)
