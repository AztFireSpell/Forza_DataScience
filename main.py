import socket
import struct
import csv
from datetime import datetime

# Configuración de red
UDP_IP = "0.0.0.0"
UDP_PORT = 5300

# Nombre del archivo con la fecha actual para no sobrescribir carreras anteriores
filename = f"forza_telemetria_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))

print(f"[*] Escuchando telemetría en el puerto {UDP_PORT}...")
print(f"[*] Guardando datos en: {filename}")
print("[*] Presiona Ctrl+C para detener y guardar el archivo.\n")

# Abrimos el archivo en modo 'append' (a)
with open(filename, mode='a', newline='') as file:
    writer = csv.writer(file)
    # Escribimos los encabezados de las columnas
    writer.writerow(['TimestampMS', 'PositionX', 'PositionZ', 'Velocidad_kmh', 'Acelerador_pct', 'Freno_pct'])
    
    try:
        while True:
            data, addr = sock.recvfrom(1024)
            
            if len(data) >= 311:
                is_race_on = struct.unpack_from('<i', data, 0)[0]
                
                if is_race_on == 1:
                    # Timestamp para saber el tiempo exacto de la muestra
                    timestamp = struct.unpack_from('<I', data, 4)[0]
                    
                    # Coordenadas espaciales (Floats de 32 bits)
                    pos_x = struct.unpack_from('<f', data, 232)[0]
                    pos_z = struct.unpack_from('<f', data, 240)[0]
                    
                    # Velocidad (Float a km/h)
                    velocidad_ms = struct.unpack_from('<f', data, 244)[0]
                    velocidad_kmh = velocidad_ms * 3.6
                    
                    # Pedales (Unsigned Bytes a porcentaje)
                    acelerador_pct = (struct.unpack_from('<B', data, 303)[0] / 255.0) * 100
                    freno_pct = (struct.unpack_from('<B', data, 304)[0] / 255.0) * 100
                    
                    # Guardar la fila en el CSV
                    writer.writerow([timestamp, pos_x, pos_z, velocidad_kmh, acelerador_pct, freno_pct])
                    
                    # Imprimir en terminal para monitoreo (opcional, pero útil)
                    print(f"\r[+] Vel: {velocidad_kmh:5.1f} | Accel: {acelerador_pct:5.1f}% | Freno: {freno_pct:5.1f}% | X: {pos_x:8.1f} | Z: {pos_z:8.1f}   ", end="")
                else:
                    print(f"\r[-] En el menú o carrera inactiva... (No se guardan datos){' ' * 20}", end="")

    except KeyboardInterrupt:
        print(f"\n\n[*] Captura detenida. Archivo '{filename}' guardado exitosamente.")
    finally:
        sock.close()