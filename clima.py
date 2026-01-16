import time
import os
import Adafruit_DHT
import Adafruit_SSD1306
from PIL import Image, ImageDraw, ImageFont

# --- Configurações do Sensor e Display OLED ---
SENSOR_TYPE = os.environ.get('SENSOR_TYPE', '11')
GPIO_PIN = int(os.environ.get('GPIO_PIN', 4))
sensor = Adafruit_DHT.DHT22 if SENSOR_TYPE == '22' else Adafruit_DHT.DHT11
width = 128
height = 64

# Cria imagem em branco para desenho
image = Image.new('1', (width, height))
draw = ImageDraw.Draw(image)

# Carrega a fonte padrão
font = ImageFont.load_default()
try:
    disp = Adafruit_SSD1306.SSD1306_128_64(rst=None)
    disp.begin()
    disp.clear()
    disp.display()
except Exception as e:
    print(f"Erro ao inicializar display: {e}")
    disp = None

print(f"Iniciando monitoramento (Sensor: DHT{SENSOR_TYPE}, GPIO: {GPIO_PIN})...")

while True:
    umidade, temperatura = Adafruit_DHT.read_retry(sensor, GPIO_PIN)

    if umidade is not None and temperatura is not None:
        # Log no console
        status = f"T: {temperatura:0.1f}C  U: {umidade:0.1f}%"
        print(f"[{time.strftime('%H:%M:%S')}] {status}")

        if disp:
            # Limpa a área da imagem
            draw.rectangle((0, 0, width, height), outline=0, fill=0)
            
            # Escreve os dados na imagem
            draw.text((0, 0), "MONITOR DE CLIMA", font=font, fill=255)
            draw.text((0, 20), f"Temp: {temperatura:0.1f} C", font=font, fill=255)
            draw.text((0, 40), f"Umid: {umidade:0.1f} %", font=font, fill=255)
            
            # Exibe no OLED
            disp.image(image)
            disp.display()
    else:
        print("Erro na leitura do sensor.")
        if disp:
            draw.rectangle((0, 0, width, height), outline=0, fill=0)
            draw.text((0, 20), "Erro no Sensor!", font=font, fill=255)
            disp.image(image)
            disp.display()

    time.sleep(2)

# except KeyboardInterrupt:
#     if disp:
#         disp.clear()
#         disp.display()
#     print("Encerrado.")