\getenv reader_password ATLAS_READER_PASSWORD

SELECT 'CREATE ROLE atlas_reader LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'atlas_reader')
\gexec

ALTER ROLE atlas_reader PASSWORD :'reader_password';
GRANT CONNECT ON DATABASE atlas TO atlas_reader;
GRANT USAGE ON SCHEMA public TO atlas_reader;
GRANT SELECT ON street_work TO atlas_reader;
