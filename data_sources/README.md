## Data Sources Component

The **data_sources** service generates realistic mock operational data to populate a PostgreSQL operational database. This simulates a real e-commerce application and provides Airflow with source data to demonstrate incremental ETL loading.

### Directory Structure

```
data_sources/
├── app                         # Application code
│   ├── generated_data/         # Output folder for generated artifacts
│   │   ├── marketing/          # Marketing data exports (campaigns, segments, email lists)
│   │   └── weblogs/            # Web log exports (JSON and CSV formats)
│   ├── generators/             # Data generation modules
│   │   ├── db.py               # Database record generators (customers, products, orders)
│   │   ├── marketingdata.py    # Marketing campaign and segment generators
│   │   └── weblogs.py          # Web log and user session generators
│   ├── models/
│   │   └── ecommerce.py        # SQLAlchemy models for operational schema
│   ├── scripts/                # Utility scripts run inside the container
│   ├── settings.py             # Configuration and environment variables
│   └── tests/                  # Unit and integration tests
├── Dockerfile                  # Container definition
├── requirements-dev.txt        # Development dependencies (includes test libraries)
└── host
    └── scripts                 # Host-side scripts
```

### How It Works

- **Container Execution**: The `dwh_data_generator` service is run using scripts from data_sources/scripts and interacts with the `dwh_fake_operational_db` PostgreSQL database to create customer, product, and order records using Faker. The scripts open temporary `dwh_data_generator` containers, which are stopped and removed after script execution.
- **Data Storage**: Database records (customers, orders, products, order items) are persisted in the `dwh_fake_operational_db` PostgreSQL service. Generated files (CSV exports, JSON web logs, marketing campaign data) are written to `data_sources/app/generated_data/` and mounted as a volume for host access.
- **Testing**: Run the test suite locally using `data_sources/host/scripts/run_tests.sh`, which executes tests inside the container against a temporary SQLite test database.

### Host side scripts (data_sources/host/scripts)

| Script Name      | Function                                                                     |
| ---------------- | ---------------------------------------------------------------------------- |
| generate_data.sh | Generates a full set of fake data for the project                            |
| init_db.sh       | Initializes the database with schema and initial configuration               |
| reset_all.sh     | Resets all data and configurations to a clean state. All data willl be lost. |
| run_tests.sh     | Executes the test suite for the project                                      |

---