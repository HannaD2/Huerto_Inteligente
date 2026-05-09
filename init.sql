-- Script de inicialización automática.
-- PostgreSQL ejecuta este archivo la primera vez que el contenedor arranca.

CREATE TABLE IF NOT EXISTS diagnosticos (
    id            SERIAL PRIMARY KEY,
    url_imagen    TEXT,
    pregunta_usuario TEXT,
    respuesta_ia  TEXT,
    created_at    TIMESTAMP DEFAULT NOW()
);
