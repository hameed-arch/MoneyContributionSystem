# Trust Monthly Contribution Management System - Frontend

This is the Angular frontend for the **Trust Monthly Contribution Management System**, communicating with the Python FastAPI backend via REST APIs.

## Quick Start

### 1. Start the FastAPI Backend
Ensure the backend is running first:
```bash
cd ../backend
uvicorn main:app --reload --port 8000
```
Swagger UI available at: `http://127.0.0.1:8000/docs`

### 2. Start the Angular Application
```bash
npm start
# or
ng serve
```
Open your browser at `http://localhost:4200/`.

### 3. Build & Tests
```bash
# Build production bundle
npm run build

# Run unit tests
npm test -- --watch=false
```

For full details on architecture, database structure, REST endpoints, duplicate protection, and Excel export, see the main [README.md](../README.md).
