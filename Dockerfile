FROM node:24-bookworm-slim AS ui
WORKDIR /studio/frontend
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM nginx:alpine AS web
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=ui /studio/frontend/dist /usr/share/nginx/html

FROM python:3.12-slim AS api
ENV PYTHONPATH=/studio/backend PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /studio
COPY backend/requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt && useradd -u 10001 --create-home studio
COPY backend/ ./backend/
COPY --from=ui /studio/frontend/dist ./frontend/dist
USER studio
EXPOSE 8000
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
