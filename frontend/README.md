# Sudopod Frontend

The frontend dashboard for Sudopod - Synthetix Foundry synthetic data generation platform.

## Tech Stack

- **Framework**: [Next.js 14](https://nextjs.org/) with App Router
- **Package Manager**: pnpm
- **Styling**: [Tailwind CSS](https://tailwindcss.com/) with dark theme default
- **Language**: TypeScript
- **E2E Testing**: [Playwright](https://playwright.dev/)
- **Build Output**: Standalone (optimized for Docker deployment)

## Getting Started

### Prerequisites

- Node.js 18+
- pnpm (`npm install -g pnpm`)

### Installation

```bash
# Install dependencies
pnpm install

# Run development server
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000) to view the application.

### Build

```bash
# Create production build
pnpm build

# Start production server
pnpm start
```

The build is configured with `output: 'standalone'` for optimized Docker deployments.

## Project Structure

```
frontend/
├── src/
│   ├── app/                    # Next.js App Router
│   │   ├── globals.css         # Global styles & Tailwind
│   │   ├── layout.tsx          # Root layout with header/footer
│   │   └── page.tsx            # Dashboard page
│   ├── components/             # React components
│   │   ├── Button.tsx          # Styled button component
│   │   ├── DataSourceCard.tsx  # Data source selection card
│   │   ├── Icons.tsx           # SVG icon components
│   │   ├── PipelineProgress.tsx # 9-stage pipeline visualization
│   │   ├── TableProgress.tsx   # Per-table progress display
│   │   └── VictoryOverlay.tsx  # "Sudo Won!" celebration animation
│   ├── lib/
│   │   └── api.ts              # API client & WebSocket utilities
│   └── types/
│       └── index.ts            # TypeScript type definitions
├── e2e/                        # Playwright E2E tests
│   └── dashboard.spec.ts       # Dashboard test suite
├── next.config.mjs             # Next.js configuration
├── tailwind.config.ts          # Tailwind CSS configuration
├── playwright.config.ts        # Playwright test configuration
└── package.json                # Dependencies & scripts
```

## Features

### Dashboard
- Data source selection with connection status
- 9-stage pipeline progress visualization
- Per-table generation progress
- Privacy metrics display (k-anonymity, l-diversity, epsilon)
- "Sudo Won!" victory animation with confetti

### Dark Theme
The application uses a dark theme by default, configured in Tailwind CSS with custom color palette:
- Background: dark-950 (`#020617`)
- Cards: glass-card effect with backdrop blur
- Accents: primary (sky blue), accent (fuchsia), success (green)

### Components

#### PipelineProgress
Displays the 9-stage generation pipeline:
1. Connecting
2. Analyzing Schema
3. Detecting PII
4. Learning Patterns
5. Discovering Relations
6. Training Models
7. Planning Generation
8. Generating Data
9. Validating Output

#### VictoryOverlay
Celebration animation shown when generation completes:
- "SUDO WON" gradient text with animation
- Confetti effect with 50 animated pieces
- Stats summary (completion, errors, privacy)

## Scripts

```bash
# Development
pnpm dev          # Start dev server at localhost:3000

# Build
pnpm build        # Create production build
pnpm start        # Start production server

# Linting
pnpm lint         # Run ESLint

# Testing
pnpm test:e2e     # Run Playwright E2E tests
pnpm test:e2e:ui  # Run E2E tests with interactive UI
```

## Environment Variables

Create a `.env.local` file for local development:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

## Testing

### E2E Tests

E2E tests use Playwright and cover:
- Dashboard display and navigation
- Data source selection
- Pipeline stages visibility
- Table progress display
- Privacy metrics display
- Header navigation

```bash
# Run all E2E tests
pnpm test:e2e

# Run with UI mode (interactive)
pnpm test:e2e:ui

# Run specific test file
pnpm exec playwright test e2e/dashboard.spec.ts
```

## Docker Deployment

The Next.js build is configured for standalone output, optimized for Docker:

```dockerfile
FROM node:18-alpine AS builder
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN npm install -g pnpm && pnpm install
COPY . .
RUN pnpm build

FROM node:18-alpine AS runner
WORKDIR /app
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public
EXPOSE 3000
CMD ["node", "server.js"]
```

## Learn More

- [Next.js Documentation](https://nextjs.org/docs)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [Playwright Documentation](https://playwright.dev/docs/intro)
