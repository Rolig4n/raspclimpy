# Usando uma imagem leve de Python para Raspberry Pi (arquitetura ARM)
FROM python:3.11-slim-bookworm

# Define o diretório de trabalho dentro do container
WORKDIR /app

# Instala dependências do sistema necessárias para compilar a biblioteca do sensor e acessar o GPIO
#
# IMPORTANTE (migração de GPIO): o kernel do Raspberry Pi OS atual não expõe mais
# o /sys/class/gpio legado (usado pelo pacote antigo "Adafruit_DHT"/RPi.GPIO).
# O acesso passou a ser feito via character device (/dev/gpiochipN) através da
# libgpiod. "libgpiod2" abaixo é a lib de runtime que o Adafruit Blinka usa
# (via ctypes) para falar com essa nova interface - por isso ela já estava
# listada aqui, mesmo com o código antigo em clima.py.
RUN apt-get update && apt-get install -y \
    i2c-tools \
    python3-smbus \
    python3-pil \
    python3-numpy \
    libgpiod2 \
    python3-venv \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copia o arquivo de requisitos primeiro para aproveitar o cache do Docker
COPY requirements.txt .

# Instala as dependências do Python
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código fonte para o container
COPY clima.py .

# Define variáveis de ambiente padrão (podem ser sobrescritas no docker/podman run)
ENV SENSOR_TYPE=11
ENV GPIO_PIN=4
# Porta onde a leitura é publicada em JSON para o container do dashboard
# (consumida via HOME_CLIMATE_URL no server.js)
ENV HTTP_PORT=8084

# Documenta a porta usada para servir as leituras na rede local
EXPOSE 8084

# Comando para rodar a aplicação
# -u garante que o log do python saia em tempo real no console do Docker
CMD ["python", "-u", "clima.py"]
