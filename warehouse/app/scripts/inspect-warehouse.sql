SET NOCOUNT ON;

SELECT
    DB_NAME() AS database_name,
    s.name AS schema_name,
    t.name AS table_name,
    c.column_id,
    c.name AS column_name,
    ty.name AS data_type,
    CASE
        WHEN ty.name IN ('varchar', 'char', 'varbinary', 'binary')
            THEN CASE
                    WHEN c.max_length = -1 THEN 'MAX'
                    ELSE CAST(c.max_length AS varchar(10))
                 END
        WHEN ty.name IN ('nvarchar', 'nchar')
            THEN CASE
                    WHEN c.max_length = -1 THEN 'MAX'
                    ELSE CAST(c.max_length / 2 AS varchar(10))
                 END
        WHEN ty.name IN ('decimal', 'numeric')
            THEN CONCAT(
                    CAST(c.precision AS varchar(10)),
                    ',',
                    CAST(c.scale AS varchar(10))
                 )
        ELSE NULL
    END AS type_size_or_precision,
    CASE
        WHEN c.is_nullable = 1 THEN 'YES'
        ELSE 'NO'
    END AS is_nullable,
    CASE
        WHEN ic.object_id IS NOT NULL THEN 'YES'
        ELSE 'NO'
    END AS is_identity,
    CASE
        WHEN pk.column_id IS NOT NULL THEN 'YES'
        ELSE 'NO'
    END AS is_primary_key,
    dc.definition AS default_definition
FROM sys.schemas AS s
INNER JOIN sys.tables AS t
    ON t.schema_id = s.schema_id
INNER JOIN sys.columns AS c
    ON c.object_id = t.object_id
INNER JOIN sys.types AS ty
    ON ty.user_type_id = c.user_type_id
LEFT JOIN sys.identity_columns AS ic
    ON ic.object_id = c.object_id
   AND ic.column_id = c.column_id
LEFT JOIN
(
    SELECT
        ic.object_id,
        ic.column_id
    FROM sys.indexes AS i
    INNER JOIN sys.index_columns AS ic
        ON ic.object_id = i.object_id
       AND ic.index_id = i.index_id
    WHERE i.is_primary_key = 1
) AS pk
    ON pk.object_id = c.object_id
   AND pk.column_id = c.column_id
LEFT JOIN sys.default_constraints AS dc
    ON dc.parent_object_id = c.object_id
   AND dc.parent_column_id = c.column_id
WHERE t.is_ms_shipped = 0
ORDER BY
    s.name,
    t.name,
    c.column_id;
