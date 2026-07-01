-- Database initialization script
-- Tables are created by SQLAlchemy, this script only sets up the database charset

SET NAMES utf8mb4;

-- Create database if not exists (handled by docker-compose env, but safe to have)
CREATE DATABASE IF NOT EXISTS wms_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE wms_db;

-- Note: Data seeding is handled by the backend application on startup
-- See backend/app/seed.py for initial data
