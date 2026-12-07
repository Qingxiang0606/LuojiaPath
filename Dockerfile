FROM python:3.12-slim

WORKDIR /app

COPY server.py ai_agent.py timetable.py whu_xls.py ./
COPY sources ./sources
COPY static ./static
COPY data ./data

ENV HOST=0.0.0.0 \
    PORT=8787 \
    PUBLIC_DEMO=0 \
    STRICT_CSRF=1 \
    PYTHONUNBUFFERED=1

EXPOSE 8787

CMD ["python3", "server.py"]
