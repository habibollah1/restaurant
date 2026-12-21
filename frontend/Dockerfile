FROM node:22-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Empty keeps same-origin API calls behind the Production Nginx proxy.
ARG VITE_API_BASE_URL=
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

RUN npm run build

FROM alpine:3.20

WORKDIR /output
COPY --from=build /app/dist ./dist

# Copy built assets into the shared frontend_dist volume for Nginx.
CMD ["sh", "-c", "rm -rf /frontend_dist/* /frontend_dist/.[!.]* 2>/dev/null; cp -a /output/dist/. /frontend_dist/ && echo frontend assets ready"]
