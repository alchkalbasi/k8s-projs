FROM node:22-alpine

ENV NODE_ENV=production
WORKDIR /app
COPY backend/result/package.json backend/result/package-lock.json ./
RUN npm ci --omit=dev
COPY backend/result/server.js .
COPY frontend/result/index.html frontend/result/results.js frontend/styles.css public/

USER node
EXPOSE 8080
CMD ["node", "server.js"]
