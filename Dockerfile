FROM python:3.12-slim
WORKDIR /demo
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY --chown=10001:10001 . /demo/
RUN chown 10001:10001 /demo
USER 10001
CMD ["python", "app.py"]
