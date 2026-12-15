# Local stand-in for a Fabric Spark runtime: Python 3.12, Java 21, PySpark 4 + Delta (jars fetched once into /root/.ivy2).
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-21-jre-headless procps && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "pyspark==4.3.0" "delta-spark==4.5.0" pytest==9.2.0
WORKDIR /work
ENV PYTHONPATH=/work/src
