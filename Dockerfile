# Usando uma imagem leve de Python para Raspberry Pi (arquitetura ARM)
FROM python:3.9-slim-buster

# Define o diretório de trabalho dentro do container
WORKDIR /app

# Instala dependências do sistema necessárias para compilar a biblioteca do sensor e acessar o GPIO
RUN apt-get update && apt-get install -y \
    i2c-tools \
    python3-smbus \
    python3-pil \
    python3-numpy \
    libgpiod2 \
    python3-venv \
    && rm -rf /var/lib/apt/lists/*

# Copia o arquivo de requisitos primeiro para aproveitar o cache do Docker
COPY requirements.txt .

# Instala as dependências do Python
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código fonte para o container
COPY clima.py .

# Define variáveis de ambiente padrão (podem ser sobrescritas no docker run)
ENV SENSOR_TYPE=11
ENV GPIO_PIN=4

# Comando para rodar a aplicação
# -u garante que o log do python saia em tempo real no console do Docker
CMD ["python", "-u", "clima.py"]