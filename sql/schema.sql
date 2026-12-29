CREATE TABLE pattern (
    digest TEXT PRIMARY KEY, first_name TEXT, received TEXT,
    words INTEGER, sentences INTEGER, mean_length REAL, median_length REAL,
    deviation REAL, longest INTEGER, numbered INTEGER, flags INTEGER
);
CREATE TABLE vocabulary (
    digest TEXT, type TEXT, term TEXT, uses INTEGER,
    PRIMARY KEY (digest, type, term)
);
CREATE TABLE distribution (
    digest TEXT, length INTEGER, n INTEGER, PRIMARY KEY (digest, length)
);
