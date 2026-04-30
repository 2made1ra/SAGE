FROM node:22-alpine AS base
WORKDIR /app
COPY package.json .

FROM base AS deps
RUN npm install

FROM base AS final
COPY --from=deps /app/node_modules ./node_modules
COPY . .

EXPOSE 5173

# Vite dev server: listen on all interfaces so docker port-forward works
CMD ["npx", "vite", "--host", "0.0.0.0"]
