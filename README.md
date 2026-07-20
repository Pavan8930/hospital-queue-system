# Smart Hospital Queue & Appointment Management System

![CI](https://github.com/Pavan8930/hospital-queue-system/actions/workflows/ci.yml/badge.svg)

A production-oriented backend for managing hospital appointments, doctor scheduling, live patient queues, and medical records — built with Django, Django REST Framework, PostgreSQL, Redis, Celery, and Django Channels.

## Features

- JWT-based authentication with role-based access control (Patient, Doctor, Receptionist, Admin)
- Doctor availability scheduling with computed appointment slots
- Concurrency-safe appointment booking (protected against double-booking under real concurrent load)
- Real-time live queue via WebSockets, with emergency priority
- QR code-based patient check-in
- Async email notifications via Celery
- Reports & analytics (daily summaries, doctor load, wait-time statistics) using database-level aggregation
- Rate limiting, Redis caching, search/filtering, and audit logging
- 60+ automated tests, CI pipeline via GitHub Actions

## Tech Stack

Python 3.14 · Django 5.2 · Django REST Framework · PostgreSQL · Redis · Celery · Django Channels · JWT · Docker · Swagger (drf-spectacular) · Pytest

## API Documentation

Interactive Swagger docs available at `/api/docs/` once running locally.

## Architecture

Follows a service-layer/repository pattern — business logic lives in `services.py` files per app, keeping views thin and logic independently testable.