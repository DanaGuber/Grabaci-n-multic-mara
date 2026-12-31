"""
Auxiliar: probá esto ANTES de usar grabacion_multicamara.py.

En Windows, con 3 webcams (1 directa + 2 por hub), el orden en que
Windows les asigna el índice 0,1,2... no siempre es predecible ni
estable entre reinicios. Este script abre cada índice, muestra
la imagen 3 segundos y te dice cuál es cuál para que completes
CAM_INDICES en el script principal en el orden físico que quieras
(por ej. [izquierda, centro, derecha]).
"""
import cv2

MAX_INDICES_A_PROBAR = 6

for idx in range(MAX_INDICES_A_PROBAR):
    cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print(f"Índice {idx}: no responde")
        cap.release()
        continue

    ok, frame = cap.read()
    if not ok:
        print(f"Índice {idx}: abre pero no da imagen")
        cap.release()
        continue

    print(f"Índice {idx}: OK -> mostrando 3 segundos, fijate qué cámara es")
    t0 = cv2.getTickCount()
    while (cv2.getTickCount() - t0) / cv2.getTickFrequency() < 3:
        ok, frame = cap.read()
        if ok:
            cv2.putText(frame, f"indice {idx}", (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            cv2.imshow("Identificar camara - ESC para saltar", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()

print("\nListo. Anotá qué índice corresponde a cada cámara física.")
