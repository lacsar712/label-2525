# Build stage
FROM node:20-alpine as builder

WORKDIR /app

# Copy package files first for caching
COPY package*.json ./
# Use Taobao registry for faster install
RUN npm config set registry https://registry.npmmirror.com
# Use npm ci for clean install
RUN npm ci

COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine

# Copy build output
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx config
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
