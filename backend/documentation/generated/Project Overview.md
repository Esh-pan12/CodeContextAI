# Project Overview

## 1. Introduction
CodeContext AI is a platform designed to facilitate AI-driven documentation and code analysis. It leverages advanced AI models and natural language processing techniques to generate comprehensive documentation and insights from code repositories.

## 2. Technology Stack
- **Backend**: Python, FastAPI, SQLAlchemy, PostgreSQL, ChromaDB, Sentence Transformers, Embedding model: sentence-transformers/all-MiniLM-L6-v2, Embedding dimension: 384
- **AI Generation**: Ollama, Model: qwen2.5-coder:3b
- **Frontend**: Next.js 16.4.6, React 19.3.0, TypeScript, Tailwind CSS 4.3.3, React Syntax Highlighter

## 3. System Architecture
The system architecture consists of a backend server and a frontend web interface. The backend handles data storage, AI processing, and API requests, while the frontend provides a user-friendly interface for interacting with the system.

## 4. Core Components
- **Backend Components**:
  - **Database**: PostgreSQL for storing repository metadata and AI-generated data.
  - **ChromaDB**: A vector store for efficient retrieval of code snippets and metadata.
  - **AI Models**: Sentence Transformers for generating embeddings and Ollama for AI generation.
  - **API Routes**: FastAPI endpoints for managing repositories, processing files, and generating AI responses.
- **Frontend Components**:
  - **Next.js**: A React framework for building the web interface.
  - **Tailwind CSS**: A utility-first CSS framework for styling the interface.
  - **React Syntax Highlighter**: A library for syntax highlighting code snippets.

## 5. Implemented Features
- **Repository Management**: Users can add, update, and delete repositories.
- **File Processing**: The system processes files to extract code chunks, metadata, and embeddings.
- **AI Generation**: The system uses AI models to generate structured responses to questions about code repositories.
- **Documentation Generation**: The system generates comprehensive documentation based on AI-generated data.
- **Search and Retrieval**: Users can search for code snippets and retrieve relevant information.

## 6. Project Workflow
1. **Repository Addition**: Users can add repositories to the system by providing repository details.
2. **File Processing**: The system processes files in the repository to extract code chunks, metadata, and embeddings.
3. **AI Generation**: The system uses AI models to generate structured responses to questions about the repository.
4. **Documentation Generation**: The system generates comprehensive documentation based on AI-generated data.
5. **Search and Retrieval**: Users can search for code snippets and retrieve relevant information.
6. **Repository Management**: Users can manage their repositories by adding, updating, and deleting them.