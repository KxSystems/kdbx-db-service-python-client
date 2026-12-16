# Python client for DB Service

The DB Service Python client provides a thin wrapper over the DB Service APIs, making it easier to connect to a running service and perform client operations from Python.

Use this client to create a session, run queries, manage tables, and interact with DB Service from Python.

Examples of using the client are included below. For a comprehensive list of parameters and their meanings, refer to the [KDB-X DB Service API spec](https://code.kx.com/kdb-x/services/db-service/api/dbservice.html).

### Requirements

- Python 3.x
- A running DB Service instance


### Install

```bash
# Install the client, or upgrade an existing install
pip install --upgrade --extra-index-url https://portal.dl.kx.com/assets/pypi kdbx-db-service-client
```

For KDB-X Python installation and environment setup, see the [KDB-X Python install guide](https://code.kx.com/kdb-x/get_started/kdb-x-python-install.html).

### Connect

Create a session to connect to DB Service:

```python
import dbservice_client as dbs
import pandas as pd  # Query examples return dataframes
from datetime import datetime as dt, timezone, timedelta

# Default endpoint: localhost:8080
session = dbs.Session()

# Optional explicit endpoint
rest_session = dbs.Session(endpoint="localhost:8080")
```

### Selecting an assembly

Every call that targets an assembly takes an `assembly` argument. A service configured with
a single assembly routes there by default, so `assembly` only needs to be given when more
than one assembly is configured. Set it once for the session, or per call to override the
session default:

```python
# Route every call in this session to 'equitiesdb'
session = dbs.Session(assembly="equitiesdb")

# Route a single call elsewhere
session.list_tables(assembly="ratesdb")
session.query_sql("select count(*) from quote", assembly="ratesdb")
```

Table, import, delete and configuration export calls send `assembly` as a query parameter.
Query calls (`query_simple`, `query_sql`, `query_q`, `query_preview`) send it as
`scope.assembly` in the request body. They also take the request's `scope` object directly,
and `query_simple`, `query_q` and `query_preview` take `labels`. SQL queries cannot be routed
by `labels`, so `query_sql` rejects it.

For queries the session assembly is only a default. A query that passes its own `assembly`,
`scope` or `labels` is routed by those alone:

```python
# Target assemblies by label. The session's 'equitiesdb' default is not sent.
session.query_simple(table="quote", labels={"region": "emea"})
```

### Extra request fields

Any other field accepted by an endpoint's request body can be passed as an extra keyword
argument to the matching method. It is forwarded to the service unchanged, so new service
options can be used before the client exposes them by name. The service owns the request
schema and rejects or ignores fields it does not recognise.

### Examples

This section shows common DB Service Python client workflows, including table management, data import, querying, configuration export, deleting data, and deleting tables.

#### Managing Tables
Use these calls to define and inspect table schemas in DB Service. 

```python
# List tables (empty to begin with)
session.list_tables()

# Create partitioned table ('quote')
session.create_table(
    table="quote",
    type="partitioned",
    prtnCol="time",
    sortColsDisk=["sym"],
    sortColsOrd=["sym"],
    columns=[
        {"name": "sym", "type": "symbol", "attrMem": "grouped", "attrDisk": "parted", "attrOrd": "parted"},
        {"name": "time", "type": "timestamp"},
        {"name": "bid", "type": "float"},
        {"name": "ask", "type": "float"},
        {"name": "bsize", "type": "long"},
        {"name": "asize", "type": "long"},
        {"name": "mode", "type": "char"},
        {"name": "ex", "type": "symbol"},
    ]
)

# List tables ('quote' table returned)
session.list_tables()

# Describe the 'quote' table
session.describe_table(table="quote")
```

#### Importing Data
DB Service supports both `file-based` and `in-memory` ingest. Any file you want to import must first be copied into the DB Service `imports` staging directory, for example: `~/.kx/db-service/data/imports/`

###### Import CSV
```python
# Import a CSV file into the existing 'quote' table
job = session.import_files(table="quote", path="quote.csv.gz")

# Check the status of the above import job
session.get_import(job_id=job["jobId"])

# Import a parquet file into the existing 'quote' table
session.import_files(table='quote', path='quote.parquet')

# Import a CSV file and create the 'master' table automatically if it does not exist.
# 'types' sets the column types; without it, text columns are created as strings, not symbols
session.import_files(table="master", path="master.csv", createTable=True, types="S*SSBCHF")
```

All three import methods accept `mode="merge"` (the service default) or
`mode="overwrite"`, applied per partition, and `createTable=True` to create missing
tables. Omitted options are left to the service defaults.

###### Import Kdb database
```python
# Import the tables from the root kdb+ database directory 'quote-hdb'
session.import_database(path="quote-hdb")

# Overwrite imported partitions, creating missing tables if needed
session.import_database(path="quote-hdb", mode="overwrite", createTable=True)
```

###### Import Data

Users can import data directly from Python without file staging. By default,
pandas DataFrames and PyKX table-like data use binary REST transport, while
plain Python row/object payloads use JSON. Pass `transport="json"` or
`transport="binary"` to force a specific transport.

```python
# Objects payload imported to 'master' table
job = session.import_data(
    table="master",
    data=[
        {"sym": "TESTA", "description": "Test ETF A", "cusip": "TESTA0001", "securityType": "ETF", "testFlag": True, "ex": "Q", "roundLot": 100, "issueprice": 25.0},
        {"sym": "TESTB", "description": "Test ETF B", "cusip": "TESTB0001", "securityType": "ETF", "testFlag": True, "ex": "P", "roundLot": 100, "issueprice": 50.0},
    ],
    insert_as="objects",
)

# Rows payload imported to the 'quote' table
session.import_data(
    table="quote",
    data=[
        ["AAPL", "2026-01-21T10:00:00.000", 255.4, 255.5, 60, 45, "R", "Q"],
        ["AAPL", "2026-01-21T10:00:01.000", 255.41, 255.52, 35, 80, "R", "Q"],
    ],
    columnNames=["sym", "time", "bid", "ask", "bsize", "asize", "mode", "ex"],
    insert_as="rows",
)
# Note: for rows payload, columnNames are required.
```

#### Querying Tables
Run structured, SQL, or q queries against DB Service.

```python
# Structured query
session.query_simple(
    table="quote",
    startTS="2026.03.02D00:00:00.000",
    endTS="2026.03.03D00:00:00.000",
    sortCols=["time"],
    limit=5,
    return_as="json",
)

# SQL query
session.query_sql(
    query="SELECT * FROM master WHERE securityType LIKE 'ETF'",
    return_as="pandas",
)

# QSQL query
session.query_q(
    query='select o:first bid,h:max bid,l:min bid,c:last bid by dt:time.date,sym from quote',
    return_as="pandas",
)

# Preview (lightweight table sample)
session.query_preview(
    table="quote",
    limit=5,
    return_as="json",
)
```

> **Return format:** `return_as` may be `json`, `pandas`, or `pykx`. If omitted, it defaults to `json`.

#### User-Defined Functions (UDFs)
`session.udf` calls any user-defined function (UDF) registered on the DB Service.

> For complete UDF documentation, see [UDFs in KDB-X DB Service](https://code.kx.com/kdb-x/services/db-service/custom-code.html).

```python
# Example UDF: .fsi.getTicks
session.udf(
    "fsi/getTicks",
    {
        "table": "fxquote",
        "idList": ["EURUSD"],
        "startTS": "2026.03.02D00:00:00.000",
        "endTS": "2026.03.03D00:00:00.000",
    },
    return_as="pandas",
)

# Example UDF: .fsi.getStats
session.udf(
    "fsi/getStats",
    {
        "table": "fxquote",
        "startTS": "2026.03.02D00:00:00.000",
        "endTS": "2026.03.03D00:00:00.000",
        "groupBy": ["sym"],
        "agg": {"open": ["first", "bid"], "high": ["max", "bid"], "low": ["min", "bid"], "close": ["last", "bid"]},
        "granularity": 1,
        "granularityUnit": "day",
    },
    return_as="pandas",
)
```

##### qIPC mode
When using qIPC mode, the `udf` function automatically converts the `table` argument to a symbol and the `startTS`/`endTS` as timestamps. All other strings are sent as q strings. You must provide arguments as PyKX objects for parameters the UDF expects as symbols:

> Note: The example below uses the PyKX object `kx.q(...)` for `groupBy` and `agg`, which is only available through a licensed PyKX. With an unlicensed PyKX, use the `groupBy` and `agg` alternatives in the example instead.

```python
import pykx as kx

session = dbs.Session(mode="qipc")

session.udf(
    "fsi/getStats",
    {
        "table": "fxquote",
        "startTS": "2026.03.02D00:00:00.000",
        "endTS": "2026.03.03D00:00:00.000",
        # Licensed PyKX only
        "groupBy": kx.q("enlist `sym"),
        "agg": kx.q("`open`high`low`close!((`first;`bid);(`max;`bid);(`min;`bid);(`last;`bid))"),
        # Unlicensed PyKX alternative
        # "groupBy": kx.SymbolVector(["sym"]),
        # "agg": kx.Dictionary({
        #     kx.SymbolAtom("open"):  kx.SymbolVector(["first", "bid"]),
        #     kx.SymbolAtom("high"):  kx.SymbolVector(["max", "bid"]),
        #     kx.SymbolAtom("low"):   kx.SymbolVector(["min", "bid"]),
        #     kx.SymbolAtom("close"): kx.SymbolVector(["last", "bid"]),
        # }),
        "granularity": 1,
        "granularityUnit": kx.SymbolAtom("day"),
    },
    return_as="pandas",
)
```

##### Errors
- In REST mode a failed call raises `DbServiceError` with the HTTP status and response payload.
- In qIPC mode the error code and text are in the header, you can read these using `unwrap=False`.

#### Service Metadata
`session.get_meta` returns the DB Service metadata from the gateway's `.kxi.getMeta` API. It is a set of named tables: `api` lists every callable API, including UDFs (which have `custom` set to true) with their description and parameters; `assembly`, `schema`, `dap`, `agg` and `rc` describe the assemblies, tables and processes.

`return_as="pykx"` returns a dictionary of tables, `"pandas"` a dict of DataFrames, and `"json"` a dict of lists of records, each keyed by table name. It works in both REST and qIPC mode.

```python
# Get the metadata as a dict of DataFrames
meta = session.get_meta(return_as="pandas")

# List the custom APIs (UDFs) registered on the service
api = meta["api"]
api.loc[api["custom"], ["api", "aggFn"]]

# Tables in the database
meta["schema"][["table", "typ"]]

# Parameters of a UDF, from the JSON form
meta = session.get_meta(return_as="json")
next(a for a in meta["api"] if a["api"] == ".capmkts.spreadStats")["metadata"]["params"]
```

> Note: In qIPC mode with an unlicensed PyKX, `return_as="json"` returns nested tables such as UDF parameters column-wise (a dictionary of lists) rather than as a list of records.

#### Exporting Configuration
Export the active assembly configuration as YAML, for single-node DB Service deployments.

```python
# Return the assembly YAML as a string
assembly_yaml = session.export_assembly()
print(assembly_yaml)

# Save the assembly YAML to a file
session.export_assembly(filename="assembly.yaml")

# Export a specific assembly's configuration
session.export_assembly(assembly="ratesdb")
```

#### Deleting Data
Delete rows from a table over an optional time window and filter. Deletion is asynchronous: `delete_rows` returns a pending job, and the final outcome is read back with `get_delete`.

```python
# Delete matching rows within a time window
job = session.delete_rows(
    table="quote",
    startTS="2026.03.02D00:00:00.000",
    endTS="2026.03.03D00:00:00.000",
    filter=[["=", "sym", "AAPL"]],
)

# Check the status of the above delete job
session.get_delete(job["jobId"])

# Delete every row in the time window
session.delete_rows(
    table="quote",
    startTS="2026.03.02D00:00:00.000",
    endTS="2026.03.03D00:00:00.000",
    filter=[],
)

# Delete from a specific assembly
session.delete_rows(
    table="quote",
    startTS="2026.03.02D00:00:00.000",
    endTS="2026.03.03D00:00:00.000",
    filter=[["=", "sym", "AAPL"]],
    assembly="ratesdb",
)

# Clear a delete job's tracked status
session.cancel_delete(job["jobId"])
```

> **`filter` is mandatory.** Pass `filter=[]` to delete every row in the window. The
> explicit empty list is a safety catch, so a filter left off by accident can never widen
> a delete.

> **Omitting `startTS`/`endTS` deletes the whole table.** The window defaults to all of
> time, so bound it unless you intend to remove every row. `startTS` is inclusive and
> `endTS` is exclusive.

> **Timestamps are wall-clock.** `startTS`, `endTS` and any timestamp inside `filter`
> accept q literals or timezone-naive `datetime` objects. An aware `datetime` is rejected
> rather than silently shifted, because the delete API has no `inputTZ` field to carry the
> offset. Convert first, e.g. `ts.astimezone(timezone.utc).replace(tzinfo=None)`.

> **`cancel_delete` does not roll back.** It only clears the job's tracked status. A delete
> already applying to disk runs to completion.

#### Deleting Tables
```python
# List tables (expected: 'quote' and 'master')
session.list_tables()

# Drop the 'quote' table
session.drop_table(table="quote")

# Drop the 'master' table
session.drop_table(table="master")

# List tables (expected: no tables)
session.list_tables()
```
