"""
Grabación simultánea con 3 webcams usando threading.
Basado en el patrón de PyImageSearch (WebcamVideoStream), adaptado
para múltiples cámaras USB en Windows con un hub de baja calidad.

Equipo probado: Lenovo IdeaPad Slim (i5-1235U), Windows 11 Pro,
3x Logitech C922 Pro (1 directa a la notebook + 2 por hub USB).

Controles:
    ESPACIO  -> iniciar / cortar grabación
    ESC      -> salir del programa

Los videos se guardan en la carpeta OUTPUT_DIR, con un archivo
.mp4 por cámara por cada grabación.

La vista previa muestra las 3 cámaras en una cuadrícula 2x2
(la cuarta celda queda vacía), todas al mismo tamaño.
"""

import os
import time
import threading
from datetime import datetime

import cv2
import numpy as np

# ----------------------- CONFIGURACIÓN ----------------------- #
CAM_INDICES = [1, 2, 3]       # ajustar según cómo Windows enumere las cámaras
WIDTH, HEIGHT = 640, 480      # resolución baja = menos ancho de banda en el hub
FPS = 20                      # bajar a 15 si el hub sigue dando problemas
OUTPUT_DIR = "grabaciones"
STARTUP_DELAY = 1.5           # segundos entre la apertura de cada cámara
# ---------------------------------------------------------------- #


class CameraStream:
    """Captura continua de una cámara en un hilo propio (no bloqueante)."""

    def __init__(self, src, width=WIDTH, height=HEIGHT, fps=FPS, name="cam"):
        self.name = name
        self.src = src

        # CAP_DSHOW es clave en Windows: evita el backend MSMF que suele
        # colgarse o tardar mucho al usar varias cámaras USB en simultáneo.
        self.cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)

        if not self.cap.isOpened():
            raise RuntimeError(
                f"No se pudo abrir la cámara '{name}' (índice {src}). "
                f"Revisá el cable/puerto del hub."
            )

        # MJPG reduce muchísimo el ancho de banda USB comparado con YUY2 (RAW),
        # fundamental cuando hay 2 cámaras compartiendo un hub barato.
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, fps)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # frames frescos, no acumulados

        ok, frame = self.cap.read()
        if not ok:
            raise RuntimeError(f"La cámara '{name}' abrió pero no entrega frames.")

        self.frame = frame
        self.grabbed = ok
        self.lock = threading.Lock()
        self.stopped = False
        self.dropped_frames = 0

    def start(self):
        threading.Thread(target=self._update, daemon=True).start()
        return self

    def _update(self):
        while not self.stopped:
            ok, frame = self.cap.read()
            if ok:
                with self.lock:
                    self.grabbed = ok
                    self.frame = frame
            else:
                self.dropped_frames += 1
                time.sleep(0.005)

    def read(self):
        with self.lock:
            return None if self.frame is None else self.frame.copy()

    def stop(self):
        self.stopped = True
        time.sleep(0.1)
        self.cap.release()


def abrir_camaras(indices):
    """Abre las cámaras de a una, con pausa entre cada una para no saturar
    el hub (varias C922 iniciando negociación USB al mismo tiempo suele
    hacer que alguna falle o quede con imagen congelada)."""
    streams = []
    for i, idx in enumerate(indices):
        print(f"Abriendo cámara {i} (índice {idx})...")
        try:
            s = CameraStream(idx, name=f"cam{i}").start()
            streams.append(s)
        except RuntimeError as e:
            print(f"  ERROR: {e}")
        time.sleep(STARTUP_DELAY)
    return streams


def armar_grilla_2x2(frames, cell_w, cell_h):
    """Arma una cuadrícula 2x2 a partir de una lista de frames. Cada celda
    se fuerza a cell_w x cell_h (sin excepciones), así las 4 quedan
    siempre exactamente del mismo tamaño, sin importar la resolución
    real que haya entregado cada cámara. Si hay menos de 4 frames, las
    celdas restantes quedan en negro (vacías)."""
    celdas = []
    for f in frames:
        celdas.append(cv2.resize(f, (cell_w, cell_h), interpolation=cv2.INTER_AREA))
    while len(celdas) < 4:
        celdas.append(np.zeros((cell_h, cell_w, 3), dtype=np.uint8))

    fila_arriba = cv2.hconcat([celdas[0], celdas[1]])
    fila_abajo = cv2.hconcat([celdas[2], celdas[3]])
    return cv2.vconcat([fila_arriba, fila_abajo])


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    streams = abrir_camaras(CAM_INDICES)

    if len(streams) == 0:
        print("No se abrió ninguna cámara. Terminando.")
        return
    if len(streams) < len(CAM_INDICES):
        print(
            f"ATENCIÓN: solo se abrieron {len(streams)}/{len(CAM_INDICES)} cámaras. "
            f"Podés seguir igual, pero revisá el hub/las conexiones."
        )

    time.sleep(1.0)  # dar tiempo a que lleguen los primeros frames de todas

    recording = False
    writers = []
    video_counter = 0

    print("\nListo. ESPACIO = iniciar/cortar grabación | ESC = salir\n")

    # Ventana con tamaño fijo (2 columnas x 2 filas de WIDTH x HEIGHT).
    # Esto evita que Windows la estire de forma dispareja al redimensionarla
    # o por el escalado de pantalla, que era lo que hacía ver las celdas
    # de distinto tamaño.
    window_name = "Grabacion multi-camara (ESPACIO=grabar, ESC=salir)"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, WIDTH * 2, HEIGHT * 2)

    while True:
        frames = [s.read() for s in streams]

        if any(f is None for f in frames):
            # todavía no llegó el primer frame de alguna cámara
            continue

        resized = [cv2.resize(f, (WIDTH, HEIGHT)) for f in frames]

        if recording:
            for w, f in zip(writers, resized):
                w.write(f)
            # indicador visual de grabación en pantalla (no se graba al archivo)
            preview = [f.copy() for f in resized]
            for f in preview:
                cv2.circle(f, (20, 20), 8, (0, 0, 255), -1)
                cv2.putText(f, "REC", (35, 27), cv2.FONT_HERSHEY_SIMPLEX,
                            0.6, (0, 0, 255), 2)
        else:
            preview = resized

        combined = armar_grilla_2x2(preview, WIDTH, HEIGHT)
        cv2.imshow(window_name, combined)

        key = cv2.waitKey(1) & 0xFF

        if key == 32:  # barra espaciadora
            if not recording:
                video_counter += 1
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                writers = [
                    cv2.VideoWriter(
                        os.path.join(
                            OUTPUT_DIR,
                            f"video{video_counter:03d}_{timestamp}_cam{i}.mp4",
                        ),
                        fourcc, FPS, (WIDTH, HEIGHT),
                    )
                    for i in range(len(streams))
                ]
                recording = True
                print(f"[REC] Grabando video {video_counter:03d}...")
            else:
                recording = False
                for w in writers:
                    w.release()
                writers = []
                print(f"[OK] Video {video_counter:03d} guardado en '{OUTPUT_DIR}/'.")

        elif key == 27:  # ESC
            if recording:
                for w in writers:
                    w.release()
                print(f"[OK] Video {video_counter:03d} guardado (cortado con ESC).")
            break

    for s in streams:
        print(f"{s.name}: {s.dropped_frames} frames perdidos durante la sesión.")
        s.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()