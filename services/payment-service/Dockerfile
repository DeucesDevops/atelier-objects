FROM maven:3.10.0-eclipse-temurin-27 AS build
WORKDIR /app

COPY pom.xml .
RUN mvn -q dependency:go-offline
COPY src src
RUN mvn -q -DskipTests package

FROM eclipse-temurin:21-jre-alpine AS runtime
WORKDIR /app

RUN apk add --no-cache curl \
    && addgroup -S app \
    && adduser -S app -G app
COPY --from=build --chown=app:app /app/target/payment-service-1.0.0.jar app.jar

USER app
EXPOSE 8085
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD curl -fsS "http://127.0.0.1:${PORT:-8085}/health" || exit 1
ENTRYPOINT ["java", "-jar", "app.jar"]
