# Sudopod - Synthetix Foundry

<div align="center">

**Sovereign Data Engineering for Synthetic Data Generation**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![React 18](https://img.shields.io/badge/react-18-61dafb.svg)](https://reactjs.org/)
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
├── backend/                 # FastAPI Python backend
│   ├── app/
│   │   ├── api/            # REST API endpoints
│   │   ├── core/           # Configuration & security
│   │   ├── connectors/     # Data source connectors
│   │   ├── analyzers/      # Schema, pattern, PII analysis
│   │   ├── generators/     # Synthetic data generation
│   │   ├── models/         # Pydantic schemas
│   │   └── services/       # Business logic & pipeline
│   └── main.py             # Application entry point
├── frontend/               # React TypeScript frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API & WebSocket services
│   │   └── store/          # Zustand state management
│   └── package.json
└── docker-compose.yml      # Container orchestration
```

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

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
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

Click the **Train & Seed** button and watch the magic happen!

The pipeline will:
1. **Connect** to your data source
2. **Discover** schema and relationships
3. **Analyze** data patterns
4. **Map** relationships and hierarchies
5. **Classify** sensitivity levels
6. **Train** generation models (in secure enclave)
7. **Plan** generation order
8. **Seed** synthetic data
9. **Validate** output quality

### 4. Sudo Won!

When complete, celebrate with the "Sudo Won!" victory animation and export your data in JSON or CSV format.

## Privacy Features

### Differential Privacy (DP)

Sensitive financial data (salaries, billing rates) is protected using differential privacy:

```python
# Configure epsilon (privacy budget)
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

Feedback and evaluation text is generated using synthetic personas, preventing author attribution:

```python
# Personas available:
- Formal Mentor
- Direct Critic
- Enthusiastic Cheerleader
- Analytical Observer
- Supportive Coach
- Pragmatic Advisor
```

### Multi-View Generation

Generate different views for different audiences:

| View | Salary | Feedback | Use Case |
|------|--------|----------|----------|
| Dev/Test | Banded (Band A-E) | Synthetic | UI testing, development |
| Analytics | DP-protected | Synthetic | Statistical analysis |
| Full | Original patterns | Synthetic | Internal research |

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
POST /api/v1/generate/train-and-seed
{
  "source_id": "uuid",
  "tables": ["employees", "departments"],
  "row_multiplier": 1.5,
  "view_type": "dev_test"
}

# Get job status
GET /api/v1/jobs/{job_id}/status

# Get generated data
GET /api/v1/jobs/{job_id}/data

# Export data
POST /api/v1/jobs/{job_id}/export
{
  "format": "csv"
}
```

### WebSocket

Connect to `/api/v1/ws/status` for real-time pipeline updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/ws/status')

ws.onmessage = (event) => {
  const { event, data } = JSON.parse(event.data)

  switch (event) {
    case 'stage_started':
    case 'stage_completed':
    case 'table_progress':
    case 'sudo_won':
      // Handle updates
  }
}
```

## Configuration

### Environment Variables

```bash
# Backend
DATABASE_URL=sqlite:///./sudopod.db
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key
ENVIRONMENT=development
DEBUG=true

# Privacy defaults
DEFAULT_EPSILON=1.0
DEFAULT_DELTA=1e-5
K_ANONYMITY_THRESHOLD=5
```

### Privacy Profile

```python
PrivacyProfile(
    epsilon=1.0,              # DP budget
    delta=1e-5,               # DP delta
    k_anonymity=5,            # Minimum group size
    l_diversity=3,            # Sensitive value diversity
    salary_view="banded",     # banded, dp_protected, full
    feedback_personas=True,   # Use synthetic personas
)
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
