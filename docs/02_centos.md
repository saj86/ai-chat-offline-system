# 🎩 نصب روی CentOS 7/8 / Rocky Linux / RHEL

## مرحله ۱ — پیش‌نیازها

```bash
# CentOS 7
sudo yum update -y
sudo yum install -y epel-release
sudo yum install -y curl wget git unzip nano \
    python3 python3-pip gcc gcc-c++ make \
    openssl-devel libffi-devel \
    unixODBC unixODBC-devel

# CentOS 8 / Rocky Linux / RHEL
sudo dnf update -y
sudo dnf install -y epel-release
sudo dnf install -y curl wget git unzip nano \
    python3 python3-pip gcc gcc-c++ make \
    openssl-devel libffi-devel \
    unixODBC unixODBC-devel

python3 --version
```

## مرحله ۲ — Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh
sudo systemctl enable ollama && sudo systemctl start ollama
sleep 5
ollama --version
```

## مرحله ۳ — مدل‌ها

```bash
# 8GB:
ollama pull qwen2.5:3b
# 16GB:
ollama pull qwen2.5:7b-instruct-q4_K_M
# 32GB:
ollama pull qwen2.5:14b-instruct-q4_K_M

ollama pull nomic-embed-text
ollama pull llava:7b   # اختیاری
ollama list
```

## مرحله ۴ — Python و کتابخانه‌ها

```bash
sudo mkdir -p /opt/ai-chat
sudo chown $USER:$USER /opt/ai-chat
cd /opt/ai-chat
cp -r /path/to/ai-chat-offline-system/* .

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel

pip install fastapi uvicorn[standard] sqlalchemy alembic \
    python-multipart python-dotenv \
    python-jose[cryptography] passlib[bcrypt] \
    httpx ldap3

pip install langchain langchain-community langchain-ollama \
    chromadb sentence-transformers

pip install PyMuPDF python-docx openpyxl pandas numpy

pip install reportlab matplotlib apscheduler

# دیتابیس‌ها
pip install psycopg2-binary pymysql pymongo
```

## مرحله ۵ — SQL Server روی CentOS

```bash
# CentOS 7
sudo curl -o /etc/yum.repos.d/mssql-release.repo \
    https://packages.microsoft.com/config/rhel/7/prod.repo
sudo ACCEPT_EULA=Y yum install -y msodbcsql17 mssql-tools
pip install pyodbc

# CentOS 8 / Rocky
sudo curl -o /etc/yum.repos.d/mssql-release.repo \
    https://packages.microsoft.com/config/rhel/8/prod.repo
sudo ACCEPT_EULA=Y dnf install -y msodbcsql17
pip install pyodbc
```

## مرحله ۶ تا ۱۱

**مثل Ubuntu — مراحل ۶ تا ۱۱ از فایل 01_ubuntu.md را اجرا کنید.**

فقط تفاوت در سرویس: به جای `ubuntu` نام کاربر خودتان را بگذارید:
```bash
sudo useradd -r -s /bin/false ai-chat 2>/dev/null || true
# یا:
sudo chown -R centos:centos /opt/ai-chat
# و در فایل سرویس: User=centos
```
