\set ON_ERROR_STOP on
\getenv app_user DB_USER
\getenv app_password DB_PASSWORD
BEGIN;
CREATE ROLE :"app_user" LOGIN PASSWORD :'app_password';
\unset app_password
\ir ../sql/schema.sql
REVOKE ALL ON DATABASE :"DBNAME" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"DBNAME" TO :"app_user";
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO :"app_user";
GRANT SELECT, INSERT ON imports, sales TO :"app_user";
GRANT UPDATE (inserted_rows, existing_rows, db_conflict_rows, status) ON imports TO :"app_user";
-- SELECT ... FOR SHARE requires UPDATE on at least one column.
GRANT UPDATE (id) ON sales TO :"app_user";
COMMIT;
