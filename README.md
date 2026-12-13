# Data Warehouse Demo Project

## Overview

**This project demonstrates a modern data warehouse architecture** that separates analytical data storage from operational application logic. It showcases how to build scalable, secure, and maintainable systems for statistical data analysis and scientific data publication.

The architecture follows industry best practices by deploying a **dedicated data warehouse (MS SQL Server)** as a read-optimized analytical database, separate from the operational application database. This separation enables:

- **High-performance analytical queries** on large statistical datasets using star-schema design
- **Clean separation of concerns** between ETL/data engineering and application development
- **Enhanced security and compliance** through layered access control and query validation
- **Flexible data integration** from multiple sources (CSV files, APIs, etc.) via orchestrated pipelines

### Architecture Overview

The project is organized into **Docker Compose services** for modular deployment and development:

| Component                 | Purpose                                                                                                                                                                                                    | Technologies            |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- |
| **Data Sources**          | Generates mock e-commerce operational data (customers, orders, products, web logs, marketing campaigns) and populates the operational database; decouples mock data generation from the analytics pipeline | PostgreSQL, Python      |
| **ETL & Orchestration**   | Extracts data from the operational database and external sources, stages and cleanses it, loads into the warehouse                                                                                         | Airflow                 |
| **Data Warehouse**        | Star-schema relational database optimized for analytical queries                                                                                                                                           | MSSQL Server, Liquibase |
| **Backend**               | Application layer providing REST APIs, authentication, business logic, and permission enforcement                                                                                                          | Django                  |
| **Frontend Applications** | Web UI dashboards and interactive visualizations                                                                                                                                                           | dash                    |

---

## Getting Started

### Prerequisites

- Docker and Docker Compose: [Install Docker](https://docs.docker.com/get-docker/)
- Git: [Install Git](https://git-scm.com/downloads)
- Optional: DBeaver: [Download DBeaver](https://dbeaver.io/download/)

### Quick Start

1. **Clone the repository**
   
   ```bash
   git clone https://github.com/osolutionsgit/dwhdemo.git
   cd dwhdemo
   ```

2. **Configure the environment (Optional)**
   
    By default the start script copies the settings from .env-sample to .env and uses them for the app. If you want to make changes to these defaults, copy and customize your own version of .env before running the start script.
   
   > Make sure the default ports 8080, 1433, 8000, 8050, 5432 are available on your local development machine or change them in your .env file. Otherwise certain services will not be available.

3. **Build and start services**
   
   ```bash
   ./start_dev.sh
   ```
   
    The start script builds the images and initializes and starts the services - except the generator service - and shows the service logs in the terminal.

4. **Initialize the warehouse and application**
   
    The start script and the services themselves take care of all initializations. Check the script output for any errors or warnings. Alternatively inspect the service logs separately as follows
   
   ```bash
   ./view_logs.sh
   ```

5. **Access the interfaces**
   
   - Airflow Web UI:  http://localhost:8080/ (change port in .env <AIRFLOW_PORT>`)
     
     - The Web UI credentials for local development are as follows:
       
       - username: admin
       - password: adminpass

       <img src="assets/img/02 airflow_login.png" alt="Airflow login screen" width="300">
   
   - Django Admin UI: http://localhost:8000/admin/ (BACKEND_HOST_PORT)
     
     - username: admin
     
     - password: admin123

     <img src="assets/img/01 django_admin_login.png" alt="Django admin login screen" width="300">
   
   - Django Ninja API Swagger docs: http://localhost:8000/api/docs/
   
   - Dashboards: http://localhost:8050/ (FRONTEND_HOST_PORT)
   
   - Databases
     
     - Connect to the databases (for example using DBeaver) with the following credentials
       
       - Operational Database
         
         - Database Type: PostgreSQL
         
         - Host: localhost
         
         - Port: 5432 (FAKE_DB_PORT)
         
         - Database: operational
         
         - Username: opuser
         
         - Password: oppassword

         <img src="assets/img/03 dbeaver_postgres_create.png" alt="Postgres connction create screen" width="600">
       
       - Data Warehouse
         
         - Database Type: Microsoft SQL Server
         
         - Host: localhost
         
         - Port: 1433 (WAREHOUSE_PORT)
         
         - Database: warehouse
         
         - Username: sa
         
         - Password: MYSecretPassword2%

         <img src="assets/img/04 dbeaver_mssql_create.png" alt="Postgres connction create screen" width="600">

6. **Generate mock operational data** 
   So far the Operational Database as well as the Data Warehouse is empty. In order to generate mock source data for the data warehouse run the following script from the project root.
   
   ```bash
   ./data_sources/host/scripts/generate_data.sh
   ```

   This will populate the Operational Database as well as the flat files, that will be used to be transformed into the data warehouse data.

   The Operational database will contain these tables.

   <img src="assets/img/05 mock_operational_db.png" alt="Mock db tables" width="300">

   The generated flat files can be found in the data_sources/app/generated_data subdirectories.

   <img src="assets/img/06 mock_flat_files.png" alt="Mock flat files" width="300">


7. **Run the ETL pipelines**
   At this point the warehouse tables are empty.
   This can also be seen in the empty warehouse models in the Django admin.

   <img src="assets/img/07 django_empty_warehouse_models.png" alt="Empty warehouse models" width="600">

   To pull the mock data into the warehouse, run the ETL pipelines in Airflow.
   In Airflow go to "Dags", then run the ***etl_initial_load`*** task first. To run the task click the Trigger play button on the right.

   <img src="assets/img/08 trigger_etl_initial_load.png" alt="Trigger initial load task" width="600">

   This will load the fact orders, dim products, dim customers, and dim dates.

   To pull the data from marketing campaigns, which are stored in the flat files, into the warehouse tables run the ***etl_campaigns*** task next.

8. **View API**
   After all data have been loaded into the warehouse they are now also available in the Django admin as well as the API. Go to http://localhost:8000/api/docs (or your customized url/port) to view the API docs and run queries on the data.

9. **Dashboard**
   The API is used by the Dashboard at http://localhost:8050/ (or your customized url/port).

   <img src="assets/img/09 dashboard.png" alt="Dashboard" width="600">

---


## Next Steps

- Add row-level security policies to the warehouse
- Deploy to a cloud platform (Azure, AWS, etc.)
- Integrate automated testing and CI/CD pipelines

---

## License

This project is provided as a demo and educational resource. See [`LICENSE`](LICENSE) for details.
