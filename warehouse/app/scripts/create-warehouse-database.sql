IF NOT EXISTS (SELECT 1 FROM sys.databases WHERE name = 'warehouse')
BEGIN
    CREATE DATABASE warehouse;
    PRINT 'Database warehouse created.';
END
ELSE
BEGIN
    PRINT 'Database warehouse already exists.';
END
GO
