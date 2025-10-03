# Overview

This is a **PDF Digital Signature System** built with FastAPI that provides a modular, user-specific API for signing PDF documents. The system is designed to work in both development (local storage) and production (Google Drive) modes, with customizable signature processing logic per user.

The application dynamically generates API endpoints for each configured user, allowing each user to have personalized pre-processing and post-processing signature workflows. It downloads PDFs and signature images from URLs, applies signatures at specified coordinates, and stores the signed documents.

**Current Status**: ✅ Development mode fully operational (October 3, 2025)
- API server running on port 5000
- 3 configured users (user1, user2, user3) with custom processing modules
- Local storage active in `firmados/` directory
- All endpoints accessible at https://workspace-edwingiraldo2.repl.co

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## 1. Core Framework & API Design

**Technology Choice**: FastAPI with dynamic router generation

**Rationale**: FastAPI provides high performance, automatic API documentation, and type validation through Pydantic. The dynamic router factory pattern allows the system to create isolated API endpoints per user without code duplication.

**Key Pattern**: Router Factory Pattern
- Each user gets a dedicated router with custom endpoint (`/{user_id}/firmar-pdf`)
- User-specific modules can override signature processing logic
- Graceful fallback to default behavior if custom modules don't exist

## 2. Storage Architecture

**Dual-Mode Design**: Development (local) vs Production (Google Drive)

**Development Mode** (current implementation):
- Local filesystem storage in configurable directory (`STORAGE_PATH`)
- Files organized hierarchically: `{user_id}/{document_name}/{filename}`
- Static file serving via FastAPI's StaticFiles
- File URLs constructed from base URL + relative path

**Production Mode** (planned):
- Google Drive integration via environment flag (`USE_GOOGLE_DRIVE=true`)
- Same interface, different backend implementation
- Seamless switching via configuration

**Design Decision**: The `StorageService` abstraction allows swapping storage backends without changing business logic. Current implementation (`storage_service_dev.py`) focuses on development ease.

## 3. PDF Processing Pipeline

**Library Choice**: PyMuPDF (fitz) for PDF manipulation, Pillow for image handling

**Processing Flow**:
1. Download PDF and signature image from provided URLs
2. Convert signature to RGBA PNG format for transparency
3. Calculate coordinate transformation (y-axis inversion for PDF coordinate system)
4. Insert signature image at specified position and page
5. Return modified PDF as bytes

**Key Feature**: Coordinate system conversion - UI coordinates (top-left origin) are converted to PDF coordinates (bottom-left origin).

## 4. User Module System

**Extensibility Pattern**: Dynamic module loading with optional hooks

**Architecture**:
- Each user can have a Python module in `users/{user_id}.py`
- Two extension points:
  - `pre_process_signature()`: Modify request before signing (e.g., adjust coordinates based on document type)
  - `post_process_signature()`: Enrich response after signing (e.g., add metadata, trigger notifications)
- System works with or without custom modules

**Benefits**:
- Zero coupling between users
- Easy to add new users without modifying core code
- Custom logic isolated in user-specific files

## 5. Configuration Management

**Environment-Based Configuration**:
- `USE_GOOGLE_DRIVE`: Toggle storage backend
- `STORAGE_PATH`: Local storage directory
- `CONFIGURED_USERS`: Comma-separated list of active users
- `BASE_URL`: Base URL for file access

**AppSheet Integration**: The `AppSheetService` provides user management, currently in development mode with in-memory caching. Designed to integrate with AppSheet API for production user data.

## 6. Request/Response Models

**Type Safety**: Pydantic models for validation

**SignatureRequest Schema**:
- User identification (ID, name, email)
- Document and signature URLs
- Positioning parameters (x, y, page, dimensions)
- Optional document name for routing/organization

**Design Consideration**: Email validation via Pydantic ensures data quality. Optional dimensions allow automatic scaling from image size.

## 7. CORS & Security

**Current Configuration**: Permissive CORS for development
- All origins allowed (`allow_origins=["*"]`)
- All methods and headers permitted

**Production Consideration**: CORS settings should be restricted to specific domains in production deployment.

# External Dependencies

## Core Framework
- **FastAPI (0.104.1)**: Web framework for API endpoints
- **Uvicorn (0.24.0)**: ASGI server with standard extras (websockets, httptools)
- **Pydantic (2.5.0)**: Data validation with email validation extras

## PDF & Image Processing
- **PyMuPDF (1.23.8)**: PDF manipulation and signature insertion
- **Pillow (10.1.0)**: Image format conversion and handling

## External Communication
- **Requests (2.31.0)**: HTTP client for downloading PDFs and signatures from URLs

## Utilities
- **python-multipart (0.0.6)**: Form data parsing for file uploads
- **python-dotenv (1.0.0)**: Environment variable management

## Planned Integrations
- **Google Cloud Storage**: For production PDF storage (via `USE_GOOGLE_DRIVE` flag)
- **AppSheet API**: For user configuration and metadata management

## File System Requirements
- Local storage directory (default: `firmados/`)
- User module directory (`users/`)
- Services directory for core logic (`services/`)