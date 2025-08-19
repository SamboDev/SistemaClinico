# Etapa 1: Build
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
# Si usas Vite y rutas SPA, esto genera /dist
RUN npm run build

# Etapa 2: Nginx
FROM nginx:stable-alpine
# Copiamos el build al lugar estándar de Nginx
COPY --from=build /app/dist /usr/share/nginx/html
# Reemplazamos el vhost por defecto (sirve SPA y proxy /api al gateway)
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
