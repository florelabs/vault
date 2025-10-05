# Battle Executor Service

**Asynchronous battle simulation engine with Lua code execution**

⚠️ **Self-Contained Package**: This service is designed to be completely independent and can be moved to a separate repository. It has no dependencies on the parent monorepo's `package.json`.

---

## 🎯 Overview

The Battle Executor service is a Python-based microservice that executes player-written Lua strategies in sandboxed environments and simulates turn-based battles. It integrates with `@florelabs/battle-sdk` for type safety and validation.

### Key Features

- ✅ **Async Battle Execution** via Celery + RabbitMQ
- ✅ **Lua Code Execution** with Lupa (sandboxed LuaJIT)
- ✅ **Real-time Progress** via Server-Sent Events (SSE)
- ✅ **Result Caching** with Redis
- ✅ **Battle History** stored in PostgreSQL
- ✅ **Horizontal Scaling** with multiple workers
- ✅ **Monitoring** via Flower dashboard

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    CLIENT (Browser/API)                         │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTP POST /battles
                            │ { players: [{id, code}] }
                            v
┌─────────────────────────────────────────────────────────────────┐
│                   FastAPI Server (Port 8000)                    │
│  - POST /battles → Enqueue job                                  │
│  - GET /battles/{id} → Get result                               │
│  - GET /battles/{id}/stream → SSE real-time updates             │
└───────────────────────────┬─────────────────────────────────────┘
                            │ Publish job
                            v
┌─────────────────────────────────────────────────────────────────┐
│               RabbitMQ (Message Queue)                          │
│  Queues: battles, ranked, tournaments                           │
└───────────────────────────┬─────────────────────────────────────┘
                            │ Consume jobs
                            v
┌─────────────────────────────────────────────────────────────────┐
│              Celery Workers (Python + Lupa)                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                      │
│  │ Worker 1 │  │ Worker 2 │  │ Worker N │                      │
│  │ (4 tasks)│  │ (4 tasks)│  │ (4 tasks)│                      │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘                      │
│       │             │             │                             │
│       └─────────────┴─────────────┘                             │
│              Execute Lua Code in Sandbox                        │
│              Simulate Battle Turn-by-Turn                       │
└───────────────────────────┬─────────────────────────────────────┘
                            │ Publish updates + Store result
                            v
┌─────────────────────────────────────────────────────────────────┐
│                   Redis (Pub/Sub + Cache)                       │
│  - Pub/Sub: Real-time progress updates                          │
│  - Cache: Battle results (1 hour TTL)                           │
└─────────────────────────────────────────────────────────────────┘
                            │
                            v
┌─────────────────────────────────────────────────────────────────┐
│                PostgreSQL (Permanent Storage)                   │
│  - Battle history                                               │
│  - Player statistics                                            │
│  - Tournament results                                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Docker** and **Docker Compose** (recommended)
- OR manual setup: RabbitMQ, Redis, PostgreSQL

### Option 1: Docker Compose (Recommended)

```bash
# Clone/navigate to service directory
cd services/battle-executor

# Copy environment file
cp .env.example .env

# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f api
docker-compose logs -f worker

# Access services
# - API: http://localhost:8000
# - Flower (monitoring): http://localhost:5555
# - RabbitMQ Management: http://localhost:15672 (admin/admin)
```

### Option 2: Manual Setup

```bash
# 1. Install dependencies
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Start infrastructure services
# RabbitMQ
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 \
  -e RABBITMQ_DEFAULT_USER=admin \
  -e RABBITMQ_DEFAULT_PASS=admin \
  rabbitmq:3-management

# Redis
docker run -d --name redis -p 6379:6379 redis:7-alpine

# PostgreSQL
docker run -d --name postgres -p 5432:5432 \
  -e POSTGRES_DB=battle_executor \
  -e POSTGRES_PASSWORD=postgres \
  postgres:16-alpine

# 3. Configure environment
cp .env.example .env
# Edit .env with your settings

# 4. Start API server
python -m battle_executor.api.main

# 5. Start Celery workers (in separate terminal)
celery -A battle_executor.workers.celery_app worker \
  --loglevel=info \
  --concurrency=4 \
  --queues=battles,ranked,tournaments

# 6. Start Flower monitoring (optional, in separate terminal)
celery -A battle_executor.workers.celery_app flower --port=5555
```

---

## 📖 API Documentation

### Create Battle

```bash
POST /battles
Content-Type: application/json

{
  "players": [
    {
      "id": "player1",
      "code": "function onTurn() local enemies = sdk.scan(15) if #enemies > 0 then sdk.attack(enemies[1].id) end end",
      "name": "Aggressive Bot"
    },
    {
      "id": "player2",
      "code": "function onTurn() ... end",
      "name": "Defensive Bot"
    }
  ],
  "game_mode": "pvp"
}
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "status_url": "/battles/550e8400-e29b-41d4-a716-446655440000",
  "stream_url": "/battles/550e8400-e29b-41d4-a716-446655440000/stream",
  "message": "Battle queued successfully"
}
```

### Get Battle Status

```bash
GET /battles/{job_id}
```

**Response (when complete):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "winner": "player1",
  "turns": 45,
  "duration_seconds": 2.34,
  "replay": {
    "turns": [...]
  },
  "audit_log": [...],
  "statistics": {
    "player1": {
      "damage_dealt": 150,
      "damage_taken": 50,
      "kills": 1,
      "turns_survived": 45,
      "actions_executed": 42,
      "errors": 0
    },
    "player2": {...}
  }
}
```

### Stream Battle Progress (SSE)

```bash
GET /battles/{job_id}/stream
Accept: text/event-stream
```

**SSE Events:**
```
data: {"status": "running", "progress": 0, "turn": 0, "message": "Initializing..."}

data: {"status": "running", "progress": 50, "turn": 500}

data: {"status": "completed", "winner": "player1", "turns": 45, ...}
```

**JavaScript Client Example:**
```javascript
const eventSource = new EventSource('/battles/550e8400.../stream');

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(`Turn ${data.turn}: ${data.progress}%`);
  
  if (data.status === 'completed') {
    console.log(`Winner: ${data.winner}`);
    eventSource.close();
  }
};
```

---

## 🔧 Configuration

All configuration is done via environment variables (see `.env.example`):

### Key Settings

```env
# API Server
API_HOST=0.0.0.0
API_PORT=8000
LOG_LEVEL=info

# RabbitMQ
RABBITMQ_URL=amqp://admin:admin@localhost:5672/

# Redis
REDIS_URL=redis://localhost:6379/0

# PostgreSQL
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/battle_executor

# Celery
CELERY_WORKER_CONCURRENCY=4
CELERY_TASK_TIME_LIMIT=300  # 5 minutes

# Battle Settings
MAX_BATTLE_TURNS=1000
MAX_CODE_LENGTH=5000
MAX_MEMORY_SIZE=1024  # 1KB
EXECUTION_TIMEOUT_MS=100
```

---

## 🧪 Testing

```bash
# Install dev dependencies
pip install -r requirements.txt

# Run tests
pytest

# With coverage
pytest --cov=src --cov-report=html

# Run specific test
pytest tests/test_lua_executor.py

# Lint code
ruff check src/
black --check src/
mypy src/
```

---

## 📊 Monitoring

### Flower Dashboard

Access Celery monitoring at `http://localhost:5555`:
- View active/completed tasks
- Monitor worker health
- See task success/failure rates
- Inspect task arguments and results

### Health Check

```bash
GET /health

Response:
{
  "status": "healthy",
  "redis": "connected"
}
```

---

## 🔍 Development Workflow

### 1. Write Lua Strategy

```lua
-- my-strategy.lua
function onTurn()
  local enemies = sdk.scan(20)
  
  if #enemies > 0 then
    -- Attack closest enemy
    local target = enemies[1]
    for _, enemy in ipairs(enemies) do
      if enemy.distance < target.distance then
        target = enemy
      end
    end
    
    local result = sdk.attack(target.id)
    if not result.success then
      -- Move closer if out of range
      sdk.move(target.position.x, target.position.y)
    end
  end
end
```

### 2. Test Locally

```python
# test_strategy.py
import requests

# Create battle
response = requests.post('http://localhost:8000/battles', json={
    'players': [
        {'id': 'player1', 'code': open('my-strategy.lua').read()},
        {'id': 'player2', 'code': open('opponent-strategy.lua').read()}
    ]
})

job_id = response.json()['job_id']

# Stream progress
import sseclient
response = requests.get(f'http://localhost:8000/battles/{job_id}/stream', stream=True)
client = sseclient.SSEClient(response)

for event in client.events():
    data = json.loads(event.data)
    print(f"Turn {data.get('turn')}: {data.get('status')}")
    
    if data.get('status') == 'completed':
        print(f"Winner: {data['winner']}")
        break
```

### 3. Visualize Results

Integrate with `@florelabs/battle-viewer`:

```typescript
import '@florelabs/battle-viewer';

const result = await fetch(`/battles/${jobId}`).then(r => r.json());

const viewer = document.querySelector('battle-viewer');
viewer.setAttribute('data', JSON.stringify(result.replay));
```

---

## 🚀 Deployment

### Scaling Workers

```bash
# Scale to 5 worker containers
docker-compose up -d --scale worker=5

# Or with different concurrency
docker-compose run -d worker \
  celery -A battle_executor.workers.celery_app worker \
  --concurrency=8 --queues=ranked
```

### Production Checklist

- [ ] Change `SECRET_KEY` in `.env`
- [ ] Set `DEBUG=false`
- [ ] Configure CORS allowed origins
- [ ] Use strong passwords for RabbitMQ/PostgreSQL
- [ ] Set up SSL/TLS for API
- [ ] Configure PostgreSQL backups
- [ ] Set up monitoring/alerting
- [ ] Rate limiting on API endpoints
- [ ] Code review for player submissions

---

## 📦 Package Structure

```
services/battle-executor/
├── src/
│   └── battle_executor/
│       ├── api/
│       │   └── main.py           # FastAPI app
│       ├── workers/
│       │   ├── celery_app.py     # Celery configuration
│       │   ├── tasks.py          # Battle execution tasks
│       │   └── lua_executor.py   # Lupa integration
│       ├── services/
│       │   └── battle_simulator.py  # Core game logic
│       ├── models/
│       │   └── battle.py         # Data models
│       └── config.py             # Settings
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── setup.py
├── pyproject.toml
├── README.md
└── AGENTS.md
```

---

## 🐛 Troubleshooting

### Worker Not Processing Jobs

```bash
# Check worker logs
docker-compose logs worker

# Verify RabbitMQ connection
docker-compose exec rabbitmq rabbitmqctl list_queues

# Restart workers
docker-compose restart worker
```

### Redis Connection Issues

```bash
# Test Redis
docker-compose exec redis redis-cli ping

# Check connections
docker-compose exec redis redis-cli client list
```

### Lua Execution Errors

- Check `MAX_CODE_LENGTH` setting
- Verify Lua syntax in player code
- Check worker logs for detailed errors
- Increase `EXECUTION_TIMEOUT_MS` if needed

---

## 🤝 Contributing

See [CONTRIBUTING.md](../../CONTRIBUTING.md) for guidelines.

---

## 📄 License

MIT License - See [LICENSE](LICENSE) file

---

## 🔗 Related Packages

- **[@florelabs/battle-sdk](../../packages/battle-sdk)** - TypeScript SDK with Lua bindings
- **[@florelabs/battle-viewer](../../packages/battle-viewer)** - PixiJS battle visualization
- **[@florelabs/battle-blocks](../../packages/battle-blocks)** - Blockly visual programming

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/florelabs/vault/issues)
- **Discussions**: [GitHub Discussions](https://github.com/florelabs/vault/discussions)
- **Email**: thomas@florelabs.dev

---

## 🔮 Roadmap

- [ ] WebSocket support (alternative to SSE)
- [ ] Battle replay compression
- [ ] Advanced skill system
- [ ] Team battles (2v2, 3v3)
- [ ] Tournament bracket generation
- [ ] ELO rating system
- [ ] Battle analytics dashboard
- [ ] Python SDK generator (like Lua types)
- [ ] Rust executor alternative (for performance)
