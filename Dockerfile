# CSR News Copilot: runs the Streamlit app on port 8501
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501
# The API can be run from the same image with:
#   docker run -p 8000:8000 --env-file .env <image> uvicorn app.api:app --host 0.0.0.0
CMD ["streamlit", "run", "app/ui.py", "--server.address=0.0.0.0", "--server.port=8501"]
