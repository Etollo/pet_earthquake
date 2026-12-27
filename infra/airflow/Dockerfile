FROM apache/airflow:2.11.1

USER root

ARG SPARK_VERSION=3.5.6
ARG HADOOP_VERSION=3

ENV SPARK_HOME=/opt/spark
ENV PATH="${SPARK_HOME}/bin:${PATH}"

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends curl openjdk-17-jre-headless; \
    rm -rf /var/lib/apt/lists/*; \
    curl -fSL --retry 3 \
        -o /tmp/spark.tgz \
        "https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-hadoop${HADOOP_VERSION}.tgz"; \
    mkdir -p "${SPARK_HOME}"; \
    tar -xzf /tmp/spark.tgz -C "${SPARK_HOME}" --strip-components=1; \
    rm -f /tmp/spark.tgz; \
    curl -fSL --retry 3 -o "${SPARK_HOME}/jars/spark-sql-kafka-0-10_2.12-3.5.0.jar" \
        "https://repo1.maven.org/maven2/org/apache/spark/spark-sql-kafka-0-10_2.12/3.5.0/spark-sql-kafka-0-10_2.12-3.5.0.jar"; \
    curl -fSL --retry 3 -o "${SPARK_HOME}/jars/spark-token-provider-kafka-0-10_2.12-3.5.0.jar" \
        "https://repo1.maven.org/maven2/org/apache/spark/spark-token-provider-kafka-0-10_2.12/3.5.0/spark-token-provider-kafka-0-10_2.12-3.5.0.jar"; \
    curl -fSL --retry 3 -o "${SPARK_HOME}/jars/kafka-clients-3.5.0.jar" \
        "https://repo1.maven.org/maven2/org/apache/kafka/kafka-clients/3.5.0/kafka-clients-3.5.0.jar"; \
    curl -fSL --retry 3 -o "${SPARK_HOME}/jars/commons-pool2-2.12.0.jar" \
        "https://repo1.maven.org/maven2/org/apache/commons/commons-pool2/2.12.0/commons-pool2-2.12.0.jar"; \
    curl -fSL --retry 3 -o "${SPARK_HOME}/jars/iceberg-spark-runtime-3.5_2.12-1.9.2.jar" \
        "https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-spark-runtime-3.5_2.12/1.9.2/iceberg-spark-runtime-3.5_2.12-1.9.2.jar"; \
    curl -fSL --retry 3 -o "${SPARK_HOME}/jars/iceberg-aws-bundle-1.9.2.jar" \
        "https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-aws-bundle/1.9.2/iceberg-aws-bundle-1.9.2.jar"; \
    curl -fSL --retry 3 -o "${SPARK_HOME}/jars/hadoop-aws-3.3.4.jar" \
        "https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/3.3.4/hadoop-aws-3.3.4.jar"; \
    curl -fSL --retry 3 -o "${SPARK_HOME}/jars/aws-java-sdk-bundle-1.12.791.jar" \
        "https://repo1.maven.org/maven2/com/amazonaws/aws-java-sdk-bundle/1.12.791/aws-java-sdk-bundle-1.12.791.jar"; \
    chown -R 50000:0 "${SPARK_HOME}"

USER 50000

RUN pip install --no-cache-dir pytest
