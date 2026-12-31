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
ARG VITE_VERONICA_PLUGIN_PACKS=""
ENV VITE_VERONICA_PLUGIN_PACKS=${VITE_VERONICA_PLUGIN_PACKS}
RUN pnpm build

FROM node:26-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3000
ENV HOSTNAME=0.0.0.0

RUN addgroup -g 10001 -S studio && adduser -u 10001 -S studio -G studio
COPY --from=builder --chown=studio:studio /app/package.json ./package.json
COPY --from=builder --chown=studio:studio /app/dist/studio ./dist/studio
COPY --from=builder --chown=studio:studio /app/dist/tenant-console ./dist/tenant-console
COPY --from=builder --chown=studio:studio /app/dist/control-plane ./dist/control-plane
COPY --from=builder --chown=studio:studio /app/dist/public-surfaces ./dist/public-surfaces
COPY --from=builder --chown=studio:studio /app/public ./public
COPY --from=builder --chown=studio:studio /app/server ./server
COPY --from=builder --chown=studio:studio /app/lib ./lib
COPY --from=builder --chown=studio:studio /app/studio.policy.ts ./studio.policy.ts
COPY --from=builder --chown=studio:studio /app/extensions/policy.ts ./extensions/policy.ts
USER 10001
EXPOSE 3000
CMD ["node", "server/standalone/cli.ts"]
