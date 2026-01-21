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
│   │   ├── core/              # Configuration & settings
│   │   ├── connectors/        # Data source connectors
│   │   ├── analyzers/         # Schema, pattern, PII analysis
│   │   ├── generators/        # Synthetic data generation
│   │   ├── models/            # Pydantic schemas
│   │   └── services/          # Business logic & pipeline
│   ├── tests/                 # Unit & integration tests
│   │   ├── unit/             # Unit tests
│   │   └── integration/      # Integration tests
│   ├── pyproject.toml         # uv package configuration
│   └── main.py                # Application entry point
├── frontend/                   # Next.js 14 TypeScript frontend
│   ├── src/
│   │   ├── app/              # Next.js App Router pages
│   │   ├── components/       # React components
│   │   ├── lib/              # API client & utilities
│   │   └── types/            # TypeScript types
│   ├── e2e/                   # Playwright E2E tests
│   ├── next.config.mjs        # Next.js configuration
│   ├── tailwind.config.ts     # Tailwind CSS configuration
│   └── package.json           # pnpm dependencies
└── docker-compose.yml         # Container orchestration
```

## Tech Stack

### Backend
- **Framework**: FastAPI
- **Package Manager**: uv with pyproject.toml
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

```bash
# Clone the repository
git clone https://github.com/your-org/sudopod.git
cd sudopod

# Start all services
docker-compose up -d

# Access the application
open http://localhost:3000
```

### Manual Setup

#### Backend

```bash
cd backend

# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment and install dependencies
uv sync

# Create .env file from example
cp .env.example .env

# Run the server
uv run python main.py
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

# Run E2E tests
pnpm test:e2e
```

## Environment Configuration

All backend environment variables use the `SUDOPOD_` prefix:

```bash
# Copy example env file
cp backend/.env.example backend/.env
```

Key variables:
```bash
SUDOPOD_ENVIRONMENT=development
SUDOPOD_DEBUG=true
SUDOPOD_SECRET_KEY=your-secret-key-here
SUDOPOD_DATABASE_URL=sqlite:///./sudopod.db

# Privacy defaults
SUDOPOD_DEFAULT_EPSILON=1.0
SUDOPOD_DEFAULT_DELTA=1e-5
SUDOPOD_K_ANONYMITY=5
SUDOPOD_L_DIVERSITY=3
```

## Usage

### 1. Add a Data Source

Navigate to **Data Sources** and click **Add Source**. Configure your database connection or select a file.

Supported sources:
- **Databases**: PostgreSQL, MySQL, SQLite, SQL Server, Oracle, MongoDB
- **Files**: CSV, JSON, Parquet, Excel
- **Unstructured**: PDF, DOCX, PPTX, audio, video

### 2. Configure Generation

On the **Dashboard**:
1. Select your data source
2. Choose specific tables (or all)
3. Set the row multiplier (1x, 2x, etc.)
4. Select privacy view type:
   - **Dev/Test**: Banded values, maximum safety
   - **Analytics**: DP-protected, statistically valid

### 3. Train and Seed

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

# Test connection
POST /api/v1/sources/{id}/test
```

### Generation

```bash
# Start generation
POST /api/v1/generate
{
  "source_id": "uuid",
  "tables": ["employees", "departments"],
  "row_count": 1000,
  "view_type": "dev_test"
}

# Get job status
GET /api/v1/jobs/{job_id}

# Cancel job
POST /api/v1/jobs/{job_id}/cancel
```

### WebSocket

Connect to `/ws/jobs/{job_id}` for real-time pipeline updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/jobs/{job_id}')

ws.onmessage = (event) => {
  const { type, payload } = JSON.parse(event.data)

  switch (type) {
    case 'stage_update':
    case 'progress_update':
    case 'job_complete':
    case 'error':
      // Handle updates
  }
}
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
