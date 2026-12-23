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

The FastAPI service uses [multilingual-E5-small INT8](https://huggingface.co/Xenova/multilingual-e5-small) on CPU through ONNX Runtime. It prefixes questions with `query: ` and document sections with `passage: `, then normalizes each 384-dimensional vector. The tokenizer limits each input to 512 tokens.

The Docker build downloads the pinned tokenizer and ONNX model, then runs `python ingest.py --precompute` without network access. At startup the service loads the model from the image and seeds Chroma from `/opt/portfolio-embeddings.json`. Questions are embedded locally.

After editing Markdown files in `fastapi-ai/data`, run `docker compose up --build fastapi-ai` to refresh the image. If the vector file is missing or the model version or texts differ, startup recomputes the vectors. The model revision is pinned in `fastapi-ai/services/e5_model.py` and replaces the old `EMBEDDING_MODEL` setting.

When running from source, the first start downloads the model into the Hugging Face cache. To populate the cache ahead of time, run `python services/e5_model.py` from `fastapi-ai` with the service dependencies installed.
