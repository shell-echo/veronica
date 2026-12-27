FROM node:26-alpine AS deps
WORKDIR /app
RUN corepack enable
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

FROM node:26-alpine AS builder
WORKDIR /app
RUN corepack enable
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ARG NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN=""
ENV NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN=${NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN}
ENV NEXT_TELEMETRY_DISABLED=1
RUN pnpm build

FROM node:26-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV PORT=3000
ENV HOSTNAME=0.0.0.0

RUN addgroup -g 10001 -S studio && adduser -u 10001 -S studio -G studio
COPY --from=builder --chown=studio:studio /app/.next/standalone ./
COPY --from=builder --chown=studio:studio /app/.next/static ./.next/static
COPY --from=builder --chown=studio:studio /app/public ./public
USER 10001
EXPOSE 3000
CMD ["node", "server.js"]
