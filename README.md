# Learning Assessment System

A comprehensive AI-powered learning assessment system that provides intelligent question generation, auto-grading, knowledge graph visualization, and personalized learning paths.

## Features

- **Dynamic Question Generation**: AI-powered question generation from uploaded materials (PDF, DOCX, TXT, images)
- **Intelligent Grading**: Automatic answer evaluation with detailed feedback using LLM
- **Knowledge Graph**: Visual representation of knowledge points with error tracking
- **Error Book**: Track mistakes and receive personalized review recommendations
- **Q&A Chat**: Interactive chat with AI assistant for learning support
- **Code Practice**: Programming question generation and execution

## Tech Stack

### Backend
- **Framework**: FastAPI (Python)
- **AI/ML**: LangChain, OpenAI GPT, FAISS for RAG
- **Databases**: MongoDB, Redis, Neo4j
- **Document Processing**: PyMuPDF, Tesseract OCR

### Frontend
- **Framework**: React.js with Vite
- **UI Library**: Ant Design
- **Visualization**: D3.js for knowledge graph
- **Code Editor**: Monaco Editor

## Quick Start

### Prerequisites
- Docker and Docker Compose
- OpenAI API Key

### Installation

1. Clone the repository:
```bash
cd cutebabe
```

2. Create environment file:
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

3. Start with Docker Compose:
```bash
docker-compose up -d
```

4. Access the application:
- Frontend: http://localhost
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Development Setup

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your configuration
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
cutebabe/
├── backend/
│   ├── app/
│   │   ├── models/       # Pydantic models
│   │   ├── routes/       # API endpoints
│   │   ├── services/     # Business logic
│   │   └── utils/        # Utility functions
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   ├── services/     # API services
│   │   └── store/        # State management
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get token
- `GET /api/v1/auth/me` - Get current user info

### Knowledge Base
- `POST /api/v1/upload/knowledge-base` - Create knowledge base
- `GET /api/v1/upload/knowledge-bases` - List knowledge bases
- `POST /api/v1/upload/document/{kb_id}` - Upload document

### Questions
- `POST /api/v1/questions/generate` - Generate questions
- `POST /api/v1/questions/generate-code` - Generate code question
- `POST /api/v1/questions/quiz` - Create quiz

### Grading
- `POST /api/v1/grading/submit` - Submit answer for grading
- `POST /api/v1/grading/quiz/{quiz_id}/submit` - Submit quiz

### Knowledge Graph
- `GET /api/v1/knowledge/graph/{kb_id}` - Get knowledge graph
- `GET /api/v1/knowledge/weak-points/{kb_id}` - Get weak points

### Error Book
- `GET /api/v1/errorbook/list/{kb_id}` - List errors
- `GET /api/v1/errorbook/summary/{kb_id}` - Get error summary
- `POST /api/v1/errorbook/generate-review/{kb_id}` - Generate review questions

### Chat
- `POST /api/v1/chat/message` - Send chat message
- `POST /api/v1/chat/analyze-answer` - Analyze answer with AI

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| OPENAI_API_KEY | OpenAI API key | Required |
| MONGODB_URL | MongoDB connection URL | mongodb://localhost:27017 |
| REDIS_URL | Redis connection URL | redis://localhost:6379 |
| NEO4J_URI | Neo4j connection URI | bolt://localhost:7687 |
| SECRET_KEY | Application secret key | Change in production |

## License

MIT License
