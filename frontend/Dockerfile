FROM node:24-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS build
WORKDIR /ui
COPY package*.json ./
RUN npm ci --no-fund --no-audit
COPY index.html tsconfig.json vite.config.ts vite.demo.ts ./
COPY src src
RUN npm run build

FROM nginxinc/nginx-unprivileged:stable-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /ui/dist /usr/share/nginx/html
USER 101
HEALTHCHECK --interval=10s --timeout=4s CMD ["wget","-q","-O","/dev/null","http://127.0.0.1:8080/"]
CMD ["nginx","-g","daemon off;"]
