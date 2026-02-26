#!/bin/bash

echo "Starting Backend..."
cd backend
source ../.venv/bin/activate
python -m uvicorn server:app --host 0.0.0.0 --port 8001 --reload &
BACKEND_PID=$!

echo "Starting Frontend..."
cd ../frontend
npm start &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID" EXIT

wait
