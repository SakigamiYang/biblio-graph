import os

import psycopg
from psycopg.rows import dict_row


def main() -> None:
    with psycopg.connect(
            host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]),
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            connect_timeout=5,
            row_factory=dict_row,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    current_database() AS database_name,
                    current_user AS username,
                    current_setting(
                        'server_version'
                    ) AS version,
                    current_setting(
                        'server_encoding'
                    ) AS encoding,
                    current_setting(
                        'transaction_read_only'
                    ) AS read_only,
                    current_setting(
                        'TimeZone'
                    ) AS timezone
                """
            )

            result = cursor.fetchone()

            if result is None:
                raise RuntimeError(
                    "Database returned no connection metadata."
                )

            if result["username"] != os.environ["DB_USER"]:
                raise RuntimeError(
                    "Unexpected database user."
                )

            if result["database_name"] != os.environ["DB_NAME"]:
                raise RuntimeError(
                    "Unexpected database."
                )

            if result["read_only"] != "on":
                raise RuntimeError(
                    "Expected a read-only transaction."
                )

            if result["encoding"] != "UTF8":
                raise RuntimeError(
                    "Expected UTF-8 database encoding."
                )

            print("Database connection successful.")
            print()

            for key, value in result.items():
                print(f"{key}: {value}")


if __name__ == "__main__":
    main()
