FROM node:24-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm ci --legacy-peer-deps

COPY . .

ARG REACT_APP_API_BASE_URL=http://localhost:8000
ENV REACT_APP_API_BASE_URL=${REACT_APP_API_BASE_URL}

ARG REACT_APP_AI_SERVICE_URL=http://localhost:8002
ENV REACT_APP_AI_SERVICE_URL=${REACT_APP_AI_SERVICE_URL}

ENV REACT_APP_AI_REQUEST_TIMEOUT_MS=${REACT_APP_AI_REQUEST_TIMEOUT_MS}

RUN npm run build

FROM nginx:1.27-alpine AS runtime

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build /usr/share/nginx/html

EXPOSE 80
