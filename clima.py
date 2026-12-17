import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image, ImageDraw, ImageFont

# --- Configurações do Sensor e Display OLED ---
SENSOR_TYPE = os.environ.get('SENSOR_TYPE', '11')
GPIO_PIN = os.environ.get('GPIO_PIN', '4')

# Porta onde o container expõe a última leitura para a rede local.
HTTP_PORT = int(os.environ.get('HTTP_PORT', 8084))

# Fora da Raspberry Pi não há GPIO: o app sobe mesmo assim, apenas com o endpoint HTTP.
# use_pulseio=False é necessário em Linux/Raspberry Pi: o backend "pulseio" só existe em placas CircuitPython nativas.
try:
    import board
    import busio
    import adafruit_dht
    import adafruit_ssd1306

    pin = getattr(board, f"D{GPIO_PIN}")
    if SENSOR_TYPE == '22':
        sensor = adafruit_dht.DHT22(pin, use_pulseio=False)
    else:
        sensor = adafruit_dht.DHT11(pin, use_pulseio=False)
except Exception as e:
    print(f"Sensor indisponível, rodando sem hardware: {e}")
    sensor = None

width = 128
height = 64

# Cria imagem em branco para desenho
image = Image.new('1', (width, height))
draw = ImageDraw.Draw(image)

# Carrega a fonte padrão
font = ImageFont.load_default()
try:
    i2c = busio.I2C(board.SCL, board.SDA)
    disp = adafruit_ssd1306.SSD1306_I2C(width, height, i2c)
    disp.fill(0)
    disp.show()
except Exception as e:
    print(f"Erro ao inicializar display: {e}")
    disp = None

# --- Estado compartilhado entre a thread de leitura e a thread HTTP ---------
estado_lock = threading.Lock()
ultima_leitura = {"temperature": None, "humidity": None}


class ClimaHandler(BaseHTTPRequestHandler):
    """Serve a última leitura em JSON para o container do dashboard
    (rota consumida via HOME_CLIMATE_URL / axios.get)."""

    def do_GET(self):
        with estado_lock:
            payload = dict(ultima_leitura)

        corpo = json.dumps(payload).encode('utf-8')
        # Enquanto não houver nenhuma leitura bem-sucedida ainda, devolve 503 nao confundir "sem dado" com "zero graus".
        status = 200 if payload["temperature"] is not None else 503

        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, format, *args):
        pass


def iniciar_servidor_http():
    servidor = ThreadingHTTPServer(('0.0.0.0', HTTP_PORT), ClimaHandler)
    servidor.serve_forever()


threading.Thread(target=iniciar_servidor_http, daemon=True).start()
print(f"Servindo leituras em http://0.0.0.0:{HTTP_PORT}/ ...")
print(f"Iniciando monitoramento (Sensor: DHT{SENSOR_TYPE}, GPIO: {GPIO_PIN})...")


def ler_sensor(max_tentativas=5):
    # Tenta ler o sensor algumas vezes antes de desistir.
    for _ in range(max_tentativas):
        try:
            temperatura = sensor.temperature
            umidade = sensor.humidity
            if temperatura is not None and umidade is not None:
                return umidade, temperatura
        except RuntimeError as e:
            print(f"Leitura falhou, tentando novamente: {e}")
        time.sleep(2)
    return None, None


# Sem sensor, só mantém o processo vivo para o servidor HTTP continuar respondendo.
while sensor is None:
    time.sleep(60)

while True:
    umidade, temperatura = ler_sensor()

    if umidade is not None and temperatura is not None:
        # Log no console
        status = f"T: {temperatura:0.1f}C  U: {umidade:0.1f}%"
        print(f"[{time.strftime('%H:%M:%S')}] {status}")

        # Atualiza o estado consultado pelo endpoint HTTP
        with estado_lock:
            ultima_leitura["temperature"] = round(temperatura, 1)
            ultima_leitura["humidity"] = round(umidade, 1)

        if disp:
            # Limpa a área da imagem
            draw.rectangle((0, 0, width, height), outline=0, fill=0)

            # Escreve os dados na imagem
            draw.text((0, 0), "MONITOR DE CLIMA", font=font, fill=255)
            draw.text((0, 20), f"Temp: {temperatura:0.1f} C", font=font, fill=255)
            draw.text((0, 40), f"Umid: {umidade:0.1f} %", font=font, fill=255)

            # Exibe no OLED
            disp.image(image)
            disp.show()
    else:
        # Mantém a última leitura válida publicada no endpoint
        print("Erro na leitura do sensor.")
        if disp:
            draw.rectangle((0, 0, width, height), outline=0, fill=0)
            draw.text((0, 20), "Erro no Sensor!", font=font, fill=255)
            disp.image(image)
            disp.show()

    time.sleep(2)

# except KeyboardInterrupt:
#     if disp:
#         disp.fill(0)
#         disp.show()
#     print("Encerrado.")