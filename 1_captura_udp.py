import socket
import struct
import csv
import os
from datetime import datetime

# --- CONFIGURACIÓN DE RED ---
UDP_IP = "0.0.0.0"
UDP_PORT = 5300  # Configura este mismo puerto en Forza (Ajustes > HUD > Salida de datos)

# Creamos carpeta para mantener ordenadas las sesiones
os.makedirs("datos", exist_ok=True)
filename = os.path.join("datos", f"sesion_forza_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))

COLUMNAS = [
    "TimestampMS", "Vuelta", "Distancia_Total_m",
    "PositionX", "PositionZ",
    "Velocidad_kmh", "Acelerador_pct", "Freno_pct", "Volante_pct", "Marcha",
    "RPM_Actual", "RPM_Max",
    "G_Lateral", "G_Longitudinal",
    "Susp_Max", "Slip_Max",
    "Combustible_pct",
    "Desgaste_FL", "Desgaste_FR", "Desgaste_RL", "Desgaste_RR",
    "CarOrdinal", "TrackOrdinal"
]

print(f"[*] Escuchando telemetría UDP en el puerto {UDP_PORT}...")
print(f"[*] Archivo de salida: {filename}")
print("[*] Presiona Ctrl+C para cerrar el archivo de forma segura.\n")

# Apertura única del archivo para aprovechar el buffering del SO y cuidar el SSD
with open(filename, mode="a", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(COLUMNAS)

    try:
        while True:
            data, _ = sock.recvfrom(1024)
            tamano = len(data)

            # Aceptamos formato Dash estándar (311 bytes) o FM 2023 extendido (331 bytes)
            if tamano >= 311:
                is_race_on = struct.unpack_from("<i", data, 0)[0]

                if is_race_on == 1:
                    # --- BLOQUE SLED (Bytes 0 a 231) ---
                    timestamp = struct.unpack_from("<I", data, 4)[0]
                    rpm_max = struct.unpack_from("<f", data, 8)[0]
                    rpm_actual = struct.unpack_from("<f", data, 16)[0]

                    # Aceleración local en m/s^2 dividida entre gravedad (9.81) -> Fuerzas G
                    g_lateral = struct.unpack_from("<f", data, 20)[0] / 9.81
                    g_longitudinal = struct.unpack_from("<f", data, 28)[0] / 9.81

                    # Recorrido normalizado de suspensión (0.0 a 1.0) de las 4 ruedas
                    susp = struct.unpack_from("<4f", data, 68)
                    susp_max = max(susp)

                    # Pérdida de agarre combinada (> 1.0 indica derrape o bloqueo)
                    slip = struct.unpack_from("<4f", data, 180)
                    slip_max = max(abs(s) for s in slip)

                    car_ordinal = struct.unpack_from("<i", data, 212)[0]

                    # --- BLOQUE DASH (Bytes 232 a 310) ---
                    pos_x = struct.unpack_from("<f", data, 232)[0]
                    pos_z = struct.unpack_from("<f", data, 240)[0]
                    velocidad_kmh = struct.unpack_from("<f", data, 244)[0] * 3.6

                    combustible_pct = struct.unpack_from("<f", data, 276)[0] * 100.0
                    distancia_total = struct.unpack_from("<f", data, 280)[0]

                    # LapNumber inicia en 0 en el juego; sumamos 1 para lectura humana
                    vuelta = struct.unpack_from("<H", data, 300)[0] + 1

                    acelerador_pct = (struct.unpack_from("<B", data, 303)[0] / 255.0) * 100.0
                    freno_pct = (struct.unpack_from("<B", data, 304)[0] / 255.0) * 100.0
                    marcha = struct.unpack_from("<B", data, 307)[0]
                    volante_pct = (struct.unpack_from("<b", data, 308)[0] / 127.0) * 100.0

                    # --- BLOQUE EXTRAS FM 2023 (Bytes 311 a 330) ---
                    if tamano >= 331:
                        desg_fl, desg_fr, desg_rl, desg_rr = struct.unpack_from("<4f", data, 311)
                        desg_fl *= 100.0
                        desg_fr *= 100.0
                        desg_rl *= 100.0
                        desg_rr *= 100.0
                        track_ordinal = struct.unpack_from("<i", data, 327)[0]
                    else:
                        desg_fl = desg_fr = desg_rl = desg_rr = 0.0
                        track_ordinal = -1

                    writer.writerow([
                        timestamp, vuelta, round(distancia_total, 2),
                        round(pos_x, 3), round(pos_z, 3),
                        round(velocidad_kmh, 2), round(acelerador_pct, 1),
                        round(freno_pct, 1), round(volante_pct, 1), marcha,
                        round(rpm_actual, 1), round(rpm_max, 1),
                        round(g_lateral, 3), round(g_longitudinal, 3),
                        round(susp_max, 3), round(slip_max, 3),
                        round(combustible_pct, 2),
                        round(desg_fl, 2), round(desg_fr, 2),
                        round(desg_rl, 2), round(desg_rr, 2),
                        car_ordinal, track_ordinal
                    ])

                    print(
                        f"\r[+] Vuelta {vuelta} | {velocidad_kmh:5.1f} km/h | "
                        f"RPM: {rpm_actual:5.0f} | Gas: {combustible_pct:5.1f}% | "
                        f"Desg.Max: {max(desg_fl, desg_fr, desg_rl, desg_rr):4.1f}%   ",
                        end=""
                    )
                else:
                    print(f"\r[-] En pausa o menú (sin grabar)...{' ' * 40}", end="")

    except KeyboardInterrupt:
        print(f"\n\n[*] Captura finalizada. Archivo guardado en: {filename}")
    finally:
        sock.close()