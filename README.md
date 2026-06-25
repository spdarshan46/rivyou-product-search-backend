# Rivyou Product Search Platform

A Django REST Framework backend developed for the **Rivyou Backend Developer Intern Assignment**.

## Overview

This project provides a secure Product Search API with JWT authentication and an intelligent search ranking algorithm that prioritizes relevant products.

The search engine ranks products in the following order:

1. Category Match (Highest Priority)
2. Tag Match
3. Product Name / Description Match

This ensures that searching for **"smartphone"** returns actual smartphones before chargers or back covers tagged with "smartphone".

---

# Tech Stack

* Python 3.10+
* Django 5
* Django REST Framework
* PostgreSQL
* JWT Authentication (SimpleJWT)
* drf-spectacular (Swagger/OpenAPI)
* python-dotenv

---

# Features

## Authentication

* User Registration
* User Login
* User Logout
* JWT Authentication
* User Profile
* Change Password

---

## Product APIs

* Get All Products
* Get Product By ID
* Search Products
* Category Filter
* Create Product (Admin)
* Update Product
* Delete Product

---

## Intelligent Search Ranking

Implements a three-tier ranking system.

### Tier 1

Category Match

Example:

Search:

```text
smartphone
```

Returns:

```
Category = Smartphones
```

---

### Tier 2

Tag Match

Example

```
USB Charger

Tags:
smartphone
fast-charging
portable
```

---

### Tier 3

Product Name or Description Match

Example

```
iPhone 15 Pro
```

Query

```
pro
```

---

# Project Structure

```text
Backend/
│
├── config/
├── apps/
│   ├── core/
│   ├── users/
│   ├── products/
│   └── analytics/
│
├── sample_data/
│   └── products_data.csv
│
├── manage.py
├── requirements.txt
├── README.md
└── .env.example
```

---

# Installation

## Clone Repository

```bash
git clone <repository-url>
cd Backend
```

---

## Create Virtual Environment

Windows

```bash
python -m venv venv
venv\Scripts\activate
```

Linux / macOS

```bash
python3 -m venv venv
source venv/bin/activate
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

# Environment Variables

Create a `.env` file.

Example:

```env
SECRET_KEY=your_secret_key
DEBUG=True

DB_NAME=rivyou_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

---

# Database Setup

Create migrations

```bash
python manage.py makemigrations users
python manage.py makemigrations products
```

Apply migrations

```bash
python manage.py migrate
```

Import CSV

```bash
python manage.py load_products sample_data/products_data.csv
```

---

# Run Server

```bash
python manage.py runserver
```

Server

```
http://127.0.0.1:8000/
```

---

# API Documentation

Swagger UI

```
http://127.0.0.1:8000/api/docs/
```

OpenAPI Schema

```
http://127.0.0.1:8000/api/schema/
```

---

# Authentication Endpoints

| Method | Endpoint                     |
| ------ | ---------------------------- |
| POST   | `/api/auth/register/`        |
| POST   | `/api/auth/login/`           |
| POST   | `/api/auth/logout/`          |
| POST   | `/api/auth/refresh/`         |
| GET    | `/api/auth/profile/`         |
| POST   | `/api/auth/change-password/` |

---

# Product Endpoints

| Method | Endpoint                             |
| ------ | ------------------------------------ |
| GET    | `/api/products/`                     |
| GET    | `/api/products/{id}/`                |
| GET    | `/api/products/search/?q=smartphone` |
| GET    | `/api/products/category/{category}/` |
| POST   | `/api/products/create/`              |
| PUT    | `/api/products/{id}/update/`         |
| DELETE | `/api/products/{id}/delete/`         |

---

# Search Ranking

The search algorithm follows the assignment requirements.

Priority:

1. Category Match
2. Tag Match
3. Product Name Match
4. Product Description Match

Searches are:

* Case-insensitive
* Partial matching supported
* Ranked using relevance scores
* Return rank reason

---

# CSV Import

Products are imported using a custom Django management command.

```bash
python manage.py load_products sample_data/products_data.csv
```

---

# Running Tests

Run all tests

```bash
python manage.py test
```

Run User tests

```bash
python manage.py test apps.users.tests
```

Run Product tests

```bash
python manage.py test apps.products.tests
```

---

# Assignment Highlights

* JWT Authentication
* PostgreSQL Integration
* Intelligent Search Ranking
* CSV Bulk Import
* Swagger Documentation
* RESTful API Design
* Clean Modular Architecture
* Service Layer Pattern

---

# Future Improvements

* Pagination
* Search History
* Fuzzy Search
* Redis Cache
* Celery Background Tasks
* Docker Deployment

---

# Author

**S P Darshan**

Backend Developer

GitHub:
https://github.com/spdarshan46
