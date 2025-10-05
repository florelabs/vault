#!/bin/bash

# Quick start script for battle-executor service

set -e

echo "======================================"
echo "Battle Executor - Quick Start"
echo "======================================"
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running"
    echo "Please start Docker Desktop and try again"
    exit 1
fi

echo "✅ Docker is running"
echo ""

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Error: docker-compose is not installed"
    echo "Please install docker-compose: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ docker-compose is installed"
echo ""

# Start services
echo "🚀 Starting services..."
echo ""
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be healthy..."
echo ""

# Wait for API to be ready
max_attempts=30
attempt=0

while [ $attempt -lt $max_attempts ]; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ API is ready!"
        break
    fi
    
    attempt=$((attempt + 1))
    echo "   Attempt $attempt/$max_attempts..."
    sleep 2
done

if [ $attempt -eq $max_attempts ]; then
    echo "❌ API failed to start after $max_attempts attempts"
    echo "Check logs with: docker-compose logs api"
    exit 1
fi

echo ""
echo "======================================"
echo "✅ Battle Executor is running!"
echo "======================================"
echo ""
echo "Services:"
echo "  • API:         http://localhost:8000"
echo "  • Flower:      http://localhost:5555"
echo "  • RabbitMQ:    http://localhost:15672 (guest/guest)"
echo "  • PostgreSQL:  localhost:5432"
echo "  • Redis:       localhost:6379"
echo ""
echo "Try it out:"
echo "  python examples/run_battle.py"
echo "  python examples/test_strategy.py"
echo "  python examples/tournament.py"
echo ""
echo "View logs:"
echo "  docker-compose logs -f api"
echo "  docker-compose logs -f worker"
echo ""
echo "Stop services:"
echo "  docker-compose down"
echo ""
