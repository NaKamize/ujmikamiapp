# My Portfolio

This is my personal portfolio as a software and ML engineer. It presents my experience, projects, research, and work in web development, machine learning, and information systems.

The application combines React and TypeScript with a backend built using Django and Django REST Framework. It includes sections about my experience, publications, projects, and machine learning model results.

## Project Highlights

- Overview of projects and work experience
- ML showcase with architectures, metrics, and competition results
- REST API for managing portfolio content
- Chat assistant for questions about my work
- Azure deployment using Container Apps, Static Web Apps, and supporting infrastructure

## Technologies

The frontend is built with **React 19** and **TypeScript**. The backend uses **Django**, **Django REST Framework**, **PostgreSQL**, and REST APIs. A separate AI service runs on **FastAPI**, **LangGraph**, and **ChromaDB**, using a RAG approach to retrieve relevant context from my CV and project data.

The project can be run with **Docker Compose**, while its Azure infrastructure is defined using **Terraform**.

## AI document embeddings

The FastAPI Docker build runs `python ingest.py --precompute` to save the portfolio text and BGE-M3 vectors in `/opt/portfolio-embeddings.json`. This step works without Chroma or an LLM endpoint. At startup, the service loads these vectors into Chroma. It still loads the embedding model to process incoming questions.

After editing Markdown files in `fastapi-ai/data`, run `docker compose up --build fastapi-ai` to refresh the image. When the file is missing, the text changes, or the configured model differs, the service computes fresh vectors at startup. Running from source without `EMBEDDINGS_FILE` uses that same fallback.
