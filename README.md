# Sudopod - Synthetix Foundry

<div align="center">

**Sovereign Data Engineering for Synthetic Data Generation**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

</div>

## Overview

Sudopod is a scalable, highly extensible platform for generating realistic synthetic data from any database or data source. It learns data patterns, relationships, schemas, and semantic meaning to create rich, privacy-protected synthetic data ready for testing, analytics, and AI/ML training.

### Key Features

- **Multi-Source Connectors**: PostgreSQL, MySQL, SQLite, SQL Server, CSV, JSON, Parquet, Excel, PDF, and more
- **Automatic Schema Discovery**: Learns your data structure automatically
- **Pattern Learning**: Detects distributions, correlations, and relationships
- **PII Detection & Protection**: Identifies and protects personally identifiable information
- **Differential Privacy**: Mathematical privacy guarantees for sensitive data
- **Hierarchical Data Support**: Preserves org charts and recursive relationships
- **Stylometric Protection**: Anonymizes writing styles in feedback/evaluation text
- **Multi-View Generation**: Different privacy levels for Dev, Analytics, and ML use cases
- **Real-time Progress Dashboard**: Dark-themed UI with granular status tracking
- **"Sudo Won!" Victory Animation**: Celebrate successful generations!

## Architecture

```
sudopod/
├── backend/                    # FastAPI Python backend
│   ├── app/
│   │   ├── api/               # REST API endpoints
│   │   ├── core/              # Configuration, database, Redis
│   │   ├── connectors/        # Data source connectors
│   │   ├── analyzers/         # Schema, pattern, PII analysis
│   │   ├── db/                # SQLAlchemy ORM models
│   │   ├── generators/        # Synthetic data generation
│   │   ├── models/            # Pydantic schemas
│   │   └── services/          # Business logic & pipeline
│   ├── tests/                 # Unit & integration tests
│   │   ├── unit/             # Unit tests
│   │   └── integration/      # Integration tests
│   ├── requirements.txt       # Python dependencies
│   └── main.py                # Application entry point
├── frontend/                   # Next.js 14 TypeScript frontend
│   ├── src/
│   │   ├── app/              # Next.js App Router pages
│   │   ├── components/       # React components (incl. AddSourceModal)
│   │   ├── lib/              # API client & utilities
│   │   └── types/            # TypeScript types
│   ├── e2e/                   # Playwright E2E tests
│   ├── next.config.mjs        # Next.js configuration
│   ├── tailwind.config.ts     # Tailwind CSS configuration
│   └── package.json           # pnpm dependencies
└── docker-compose.yml         # Container orchestration (Backend, Frontend, PostgreSQL, Redis)
```

## Tech Stack

### Backend
- **Framework**: FastAPI
- **Database (metadata)**: PostgreSQL 15 (via SQLAlchemy ORM)
- **Job Queue / Cache**: Redis 7
- **Testing**: pytest with pytest-asyncio
- **Environment**: Settings with `SUDOPOD_` prefix

### Frontend
- **Framework**: Next.js 14 (App Router)
- **Package Manager**: pnpm
- **Styling**: Tailwind CSS (dark theme default)
- **E2E Testing**: Playwright
- **Build Output**: Standalone

## Quick Start

### Using Docker (Recommended)

This starts the full stack: PostgreSQL, Redis, Backend (FastAPI), and Frontend (Next.js).

```bash
# Clone the repository
git clone https://github.com/your-org/sudopod.git
cd sudopod

# Start all services (Postgres, Redis, Backend, Frontend)
docker-compose up -d

# Access the application
open http://localhost:3000    # Frontend UI
open http://localhost:8000/docs  # Backend API docs (Swagger)
```

Services started:
| Service | Port | Description |
|---------|------|-------------|
| Frontend | 3000 | Next.js dashboard |
| Backend | 8000 | FastAPI server |
| PostgreSQL | 5432 | Metadata storage |
| Redis | 6379 | Job queue & cache |

### Manual Setup

#### Prerequisites

Start PostgreSQL and Redis (required for live mode):

```bash
# Start just the infrastructure services
docker-compose up -d postgres redis
```

#### Backend

```bash
cd backend

# Create virtual environment and install dependencies
pip install -r requirements.txt

# Create .env file from example
cp .env.example .env

# Run the server
python main.py
```

#### Frontend

```bash
cd frontend

# Install dependencies with pnpm
pnpm install

# Run development server
pnpm dev

# Build for production
pnpm build
```

## Environment Configuration

All backend environment variables use the `SUDOPOD_` prefix:

```bash
# Copy example env file
cp backend/.env.example backend/.env
```

Key variables:
```bash
# Core
SUDOPOD_ENVIRONMENT=development
SUDOPOD_DEBUG=true
SUDOPOD_SECRET_KEY=your-secret-key-here

# Infrastructure
SUDOPOD_DATABASE_URL=postgresql://sudopod:sudopod_secret@localhost:5432/sudopod
SUDOPOD_REDIS_URL=redis://localhost:6379/0

# Mode (false = live with real DB connections, true = demo with mock data)
SUDOPOD_DEMO_MODE=false

# Privacy defaults
SUDOPOD_DEFAULT_EPSILON=1.0
SUDOPOD_DEFAULT_DELTA=1e-5
SUDOPOD_K_ANONYMITY_THRESHOLD=5
```

Frontend environment variables (set in `docker-compose.yml` or `.env.local`):
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
NEXT_PUBLIC_DEMO_MODE=false
```

### Demo vs Live Mode

The application supports two modes:

- **Live Mode** (`SUDOPOD_DEMO_MODE=false`): Connects to real PostgreSQL for metadata storage, uses Redis for job queuing, and allows adding real database sources for synthetic data generation.
- **Demo Mode** (`SUDOPOD_DEMO_MODE=true`): Uses mock data and simulated pipeline progress. No database connections required. Good for exploring the UI.

You can toggle between modes using the **DEMO/LIVE** badge in the top-right corner of the dashboard.

## Usage

### 1. Add a Data Source

Ensure you're in **LIVE** mode (click the mode badge if it shows "DEMO").

Click the **Add** button next to "Data Sources" to open the Add Source modal:

1. Enter a **Source Name** (e.g., "Production HR Database")
2. Select the **Database Type** (PostgreSQL, MySQL, or SQLite)
3. Fill in connection details:
   - **Host**: Database server hostname (e.g., `localhost`)
   - **Port**: Database port (default: 5432 for PostgreSQL)
   - **Database**: Database name
   - **Username / Password**: Credentials
   - **SSL**: Enable if required
4. Click **Add Source**

The system will automatically:
- Save the source configuration to the metadata database
- Test the connection
- Discover available tables
- Display the source card with table count

### 2. Generate Synthetic Data

On the **Dashboard**:
1. Select your connected data source from the left panel
2. Click **Start Generation**

The backend will call the "Train and Seed" pipeline which automatically:
- Connects and discovers all tables, columns, keys, relationships, and enums
- Reads and understands the data patterns
- Generates synthetic data for all tables

### 3. Train and Seed Pipeline

Click the **Start Generation** button and watch the magic happen!

The 9-stage pipeline will:
1. **Connect** to your data source
2. **Analyze Schema** - discover tables and columns
3. **Detect PII** - identify sensitive data patterns
4. **Learn Patterns** - analyze data distributions
5. **Discover Relations** - map foreign key relationships
6. **Train Models** - build generation models (in secure enclave)
7. **Plan Generation** - create execution order
8. **Generate Data** - produce synthetic records
9. **Validate Output** - ensure quality and privacy

### 4. Sudo Won!

When complete, celebrate with the "Sudo Won!" victory animation and export your data in JSON or CSV format.

## Privacy Features

### Differential Privacy (DP)

Sensitive financial data (salaries, billing rates) is protected using differential privacy:

```python
privacy = PrivacyProfile(
    epsilon=1.0,      # Lower = more private (typical: 0.1-10)
    delta=1e-5,       # Probability of breach
    salary_view="dp_protected"
)
```

### PII Detection

Automatic detection and replacement of:
- Names, emails, phone numbers
- SSN, tax IDs, credit cards
- Addresses, IP addresses
- Dates of birth, usernames

### Stylometric Protection

Feedback and evaluation text is generated using synthetic personas, preventing author attribution.

### Multi-View Generation

Generate different views for different audiences:

| View | Salary | Feedback | Use Case |
|------|--------|----------|----------|
| Dev/Test | Banded (Band A-E) | Synthetic | UI testing, development |
| Analytics | DP-protected | Synthetic | Statistical analysis |
| Full | Original patterns | Synthetic | Internal research |

## Testing

### Backend Tests

```bash
cd backend

# Run all tests
uv run pytest

# Run unit tests only
uv run pytest tests/unit/

# Run integration tests
uv run pytest tests/integration/

# Run with coverage
uv run pytest --cov=app
```

### Frontend Tests

```bash
cd frontend

# Run linting
pnpm lint

# Run E2E tests
pnpm test:e2e

# Run E2E tests with UI
pnpm test:e2e:ui
```

## API Reference

### Health

```bash
# Health check (includes DB and Redis status in live mode)
GET /api/v1/health

# System info
GET /api/v1/info
```

### Data Sources

```bash
# List sources
GET /api/v1/sources

# Create source
POST /api/v1/sources
{
  "name": "HR Database",
  "type": "postgresql",
  "connection": {
    "host": "localhost",
    "port": 5432,
    "database": "hr_db",
    "username": "user",
    "password": "pass"
  }
}

# Test connection (also discovers tables)
POST /api/v1/sources/{id}/test

# Get tables for a source
GET /api/v1/sources/{id}/tables

# Delete source
DELETE /api/v1/sources/{id}
```

### Generation

```bash
# Train and Seed - the main entry point
POST /api/v1/generate/train-and-seed
{
  "source_id": "uuid",
  "tables": [],           # Empty = all tables
  "row_multiplier": 1.0,
  "view_type": "dev_test" # or "analytics"
}

# List jobs
GET /api/v1/jobs

# Get job status
GET /api/v1/jobs/{job_id}/status

# Cancel job
POST /api/v1/jobs/{job_id}/cancel

# Get generated data
GET /api/v1/jobs/{job_id}/data?table=employees&limit=100
```

### WebSocket

Connect to `/api/v1/ws/status` for real-time pipeline updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/ws/status')

ws.onmessage = (event) => {
  const { event: eventType, data, timestamp } = JSON.parse(event.data)
  // eventType: stage_started, stage_completed, progress_update, etc.
}

// Subscribe to a specific job
ws.send('subscribe:job-id-here')

// Ping/pong keepalive
ws.send('ping')
```

## Extending Sudopod

### Adding a New Connector

```python
from app.connectors.base import BaseConnector, register_connector
from app.models.schemas import DataSourceType

@register_connector(DataSourceType.MY_DATABASE)
class MyDatabaseConnector(BaseConnector):
    def connect(self) -> bool:
        # Implement connection
        pass

    def get_tables(self) -> List[str]:
        # Return table names
        pass

    # ... implement other methods
```

### Adding a New Generator

```python
from app.generators.base import BaseGenerator, register_generator

@register_generator("my_generator")
class MyGenerator(BaseGenerator):
    def train(self, data: List[Dict]) -> bool:
        # Learn patterns
        pass

    def generate(self, count: int) -> Iterator[Dict]:
        # Generate synthetic records
        pass
```

## Roadmap

- [ ] Advanced ML models (GANs, VAEs, Transformers)
- [ ] Cloud storage connectors (S3, Azure Blob, GCS)
- [ ] Scheduled/recurring generation
- [ ] Data versioning and lineage
- [ ] Custom anonymization rules
- [ ] API authentication and RBAC
- [ ] Kubernetes deployment charts

## Contributing

We welcome contributions! Please open an issue or submit a pull request.

## License

MIT License - see LICENSE for details.

---

<div align="center">

**Built with the Synthetix Foundry Architecture**

*"Sudo Won!" - The victory cry of successful synthetic data generation*

</div>
