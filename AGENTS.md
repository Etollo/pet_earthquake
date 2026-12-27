# Инструкции для агента

## Как работать с ошибками

Если пользователь просит исправить ошибку, сначала:

1. Собрать факты: посмотреть статусы контейнеров, логи задачи, код DAG и конфигурацию.
2. Сформулировать план действий.
3. Перепроверить план на риски и побочные эффекты.
4. Показать план пользователю и дождаться подтверждения.
5. Только после подтверждения вносить изменения.

Не применять исправления до явного согласия пользователя.

## Перед коммитом

Перед каждым коммитом обязательно проверить, какие файлы попадут в индекс:

1. `git status --short --untracked-files=all` — просмотреть все изменённые и новые файлы.
2. `git status --ignored --short` — отдельно проверить, не игнорируются ли нужные
   файлы и не остались ли незамеченными временные артефакты.
3. Если в индекс попадают файлы, которые не должны быть в репозитории (сгенерированные
   файлы, кэш, логи, локальные данные, секреты, результаты запусков), добавить
   соответствующие правила в `.gitignore` и убедиться через
   `git check-ignore -v <path>`, что они действительно игнорируются.
4. Проверить, что в коммит не попадают `credentials.json`, `.env`, локальные
   volume-данные и прочие секреты.
5. Только после этого делать коммит и push.

## План: ошибка HTTP 403 при записи в MinIO

Симптом: задача Airflow (например, `earthquake_raw_from_api_to_s3` →
`get_and_transfer_api_data_to_s3`) падает в DuckDB с ошибкой:

```text
_duckdb.HTTPException: HTTP Error ... Forbidden (HTTP code 403)
```

### Диагностика

1. Проверить статус контейнеров и состояние задачи:
   - `docker compose ps -a`;
   - при необходимости `airflow tasks states-for-dag-run`.
2. Найти лог упавшей задачи в `infra/airflow/logs/dag_id=.../run_id=.../task_id=.../attempt=*.log`.
3. Убедиться, что ошибка возникает именно при записи в `http://minio:9000`.
4. Сравнить credentials, не выводя секреты в лог:
   - Airflow Variables `access_key` и `secret_key`;
   - переменные MinIO (`MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` или устаревшие `MINIO_ACCESS_KEY` / `MINIO_SECRET_KEY`);
   - совпадение с `credentials.json`.
   Сравнивать по длине/хешу или через безопасную проверку.
5. Проверить доступ к бакету `earthquake` из MinIO и разрешение имени `minio` из Airflow.
6. Зафиксировать, какие credential-источники используются DAG-ами.

### Основной план исправления

1. В `docker-compose.yaml` у `minio` заменить устаревшие переменные:
   - `MINIO_ACCESS_KEY` → `MINIO_ROOT_USER`;
   - `MINIO_SECRET_KEY` → `MINIO_ROOT_PASSWORD`.
2. Пробросить те же переменные в `x-airflow-common-env`, чтобы Airflow и
   `airflow-init` использовали единый источник credentials.
3. В `airflow-init` добавить установку Airflow Variables `access_key` и
   `secret_key` из `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD`. Это должно работать
   и на чистом volume Airflow.
4. Применить изменения через `docker compose up -d`.
5. Проверить, что `airflow-init` завершился с кодом `0`, а существующие данные
   MinIO и бакет `earthquake` сохранились.
6. Проверить Airflow Variables без вывода их значений в лог.
7. Проверить задачу изолированно через `airflow tasks test`, затем убедиться,
   что запись в MinIO прошла без `403`.
8. Через `mc stat` проверить наличие ожидаемого объекта в MinIO.
9. При необходимости сделать clear/retry задачи и проверить следующий DAG,
   который читает этот файл.

### Альтернатива

Если `access_key` / `secret_key` должны оставаться для внешнего S3:

- завести отдельные Airflow Variables `minio_access_key` и `minio_secret_key`;
- переключить DAG-и на эти переменные;
- при необходимости создать отдельного пользователя в MinIO.

### Ограничения

- Не выводить секреты в ответы и логи.
- `credentials.json` не коммитить и не изменять без необходимости.
- Правки в DAG-ах не нужны, если DAG-и уже работают с `minio:9000` и
  правильное исправление — синхронизировать credentials.
- Перед финальными изменениями проверять `docker compose config`.

## План: ошибка Airflow-задачи из-за connection или таблицы

Применимо к задачам вида `SQLExecuteQueryOperator`, `SparkSubmitOperator` и другим
операторам, которым нужен connection или объект в DWH.

### Диагностика

1. Проверить статусы контейнеров: `docker compose ps -a`.
2. Посмотреть состояние задач DAG-а:
   `airflow tasks states-for-dag-run <dag_id> <run_id>`.
3. Найти лог последней попытки упавшей задачи:
   `infra/airflow/logs/dag_id=.../run_id=.../task_id=.../attempt=*.log`.
   Читать именно последнюю попытку по времени изменения.
4. Проверить наличие и параметры connection:
   - `airflow connections list`;
   - `airflow connections get <conn_id>`.
5. Сверить `conn_id` в DAG-е с `docker-compose.yaml` и блоком `airflow-init`.
   Если connection там не создаётся — это причина.
6. Проверить целевые объекты DWH через `psql` (схемы, таблицы, наличие данных).
7. Учитывать цепочку DAG-ов: `ExternalTaskSensor` может быть успешным, а
   следующая SQL-задача падать из-за отсутствующего connection или таблицы.

### Основной план исправления

1. Сформулировать, какой connection и с какими параметрами отсутствует.
   Параметры брать из `docker-compose.yaml`:
   `host` — имя сервиса, `port`, `login`, `password`, `schema` — имя БД.
2. Добавить создание connection в `airflow-init` в `docker-compose.yaml`.
   Делать идемпотентно: `airflow connections delete <id> || true`, затем
   `airflow connections add <id> ...`.
3. При необходимости пересоздать/перезапустить `airflow-init` и убедиться, что он
   завершился с кодом `0`.
4. Проверить connection через `airflow connections get <id>` и тестовое
   подключение из worker-а (`SELECT 1` через соответствующий hook).
5. Проверить упавшую задачу изолированно через `airflow tasks test`.
6. Если после этого падает следующая задача из-за отсутствующей таблицы — не
   создавать её без подтверждения структуры. Согласовать DDL (имена колонок,
   типы, ключи) и применять через `CREATE TABLE IF NOT EXISTS`.
7. После исправления проверить полный прогон DAG-а и downstream-задачи.

### Проверка плана на риски

- Добавление connection не изменяет данные DWH.
- Параметры connection должны указывать на имя сервиса из compose, а не на
  `localhost` (внутри контейнера он не подходит).
- `airflow-init` должен создавать connection идемпотентно, чтобы повторный
  запуск не завершался ошибкой.
- Не выводить пароли и секреты в ответы и логи.
- Проверка `airflow tasks test` безопасна и показывает следующую ошибку без
  ожидания retries.
- Перед финальными изменениями проверять `docker compose config`.

### Известное состояние проекта

- DAG-и `earthquake_fct_avg_day_earthquake` и
  `earthquake_fct_count_day_earthquake` используют connection `dwh_postgres`.
- Сервис DWH: `dwh-postgres`, БД/пользователь `dwh`, порт `5432`.
- `airflow-init` на момент записи создаёт только `spark_default`; connection
  `dwh_postgres` нужно добавить.
- В DWH существуют схемы `ods`, `stg`, `dm` и таблица `ods.fact_earthquake`;
  таблицы `dm.fct_avg_day_earthquake` и `dm.fct_count_day_earthquake` могут
  отсутствовать — проверять перед запуском.
