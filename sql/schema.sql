-- Apply once to an empty DataFlow database.
CREATE TABLE imports (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    filename text NOT NULL CHECK (filename <> ''),
    imported_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_rows integer NOT NULL CHECK (total_rows BETWEEN 1 AND 50000),
    valid_rows integer NOT NULL CHECK (valid_rows >= 0),
    invalid_rows integer NOT NULL CHECK (invalid_rows >= 0),
    duplicate_rows integer NOT NULL CHECK (duplicate_rows >= 0),
    conflict_rows integer NOT NULL CHECK (conflict_rows >= 0),
    inserted_rows integer NOT NULL DEFAULT 0 CHECK (inserted_rows >= 0),
    existing_rows integer NOT NULL DEFAULT 0 CHECK (existing_rows >= 0),
    db_conflict_rows integer NOT NULL DEFAULT 0 CHECK (db_conflict_rows >= 0),
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'ok', 'partial', 'rejected')),
    CHECK (total_rows = valid_rows + invalid_rows + duplicate_rows + conflict_rows),
    CHECK (status = 'pending' OR valid_rows = inserted_rows + existing_rows + db_conflict_rows)
);

CREATE TABLE sales (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sale_id varchar(64) COLLATE "C" UNIQUE NOT NULL
        CHECK (sale_id <> '' AND sale_id = btrim(sale_id)),
    import_id bigint NOT NULL REFERENCES imports(id),
    sale_date date NOT NULL CHECK (sale_date BETWEEN DATE '0001-01-01' AND DATE '9999-12-31'),
    product text COLLATE "C" NOT NULL CHECK (btrim(product) <> ''),
    category text COLLATE "C" NOT NULL CHECK (btrim(category) <> ''),
    quantity integer NOT NULL CHECK (quantity BETWEEN 1 AND 1000000),
    unit_price integer NOT NULL CHECK (unit_price BETWEEN 1 AND 100000000)
);

CREATE INDEX sales_date_idx ON sales (sale_date);
CREATE INDEX sales_import_idx ON sales (import_id);
