FROM ghcr.io/prefix-dev/pixi:0.86.0 AS pixi
FROM debian:trixie-slim
COPY --from=pixi /usr/local/bin/pixi /usr/local/bin/pixi
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 platform \
    && mkdir -p /app /var/lib/platform /opt/dagster \
    && chown -R platform:platform /app /var/lib/platform /opt/dagster
WORKDIR /app
USER platform
ENV HOME=/home/platform \
    WAREHOUSE_PATH=/var/lib/platform/warehouse.duckdb \
    REPORT_DATA_PATH=/var/lib/platform/report_data.parquet
COPY --chown=platform:platform pyproject.toml pixi.lock ./
RUN pixi install --locked && rm -rf /home/platform/.cache
COPY --chown=platform:platform dbt ./dbt
COPY --chown=platform:platform src ./src
COPY --chown=platform:platform report ./report
RUN pixi run report-install && rm -rf /home/platform/.npm
# Parse the dbt project into the component state that runs and the code location load.
RUN pixi run dg utils refresh-defs-state
COPY --chown=platform:platform config /opt/dagster
