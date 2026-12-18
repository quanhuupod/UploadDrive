FROM node:22-slim AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:22-slim
WORKDIR /app
ENV NODE_ENV=production PORT=3000 DATABASE_PATH=/data/shop.db UPLOAD_DIR=/data/uploads
COPY package*.json ./
RUN npm ci --omit=dev
COPY --from=build /app/build ./build
COPY scripts ./scripts
COPY app/lib/db.server.ts ./app/lib/db.server.ts
VOLUME /data
EXPOSE 3000
CMD ["npm", "start"]
