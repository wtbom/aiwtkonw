FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖（只需 gcc 编译包）
RUN apt-get update && apt-get install -y gcc g++ && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 内存优化：限制 PyTorch/HF 线程数
ENV OMP_NUM_THREADS=1
ENV MKL_NUM_THREADS=1
ENV TOKENIZERS_PARALLELISM=false
ENV HF_HUB_DISABLE_PROGRESS_BARS=1

EXPOSE 8000

# 单 worker 节省内存（服务器只有 1.8G 内存）
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
