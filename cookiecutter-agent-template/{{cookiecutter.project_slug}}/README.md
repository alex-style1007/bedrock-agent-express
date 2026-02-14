# {{ cookiecutter.project_name }}

{{ cookiecutter.description }}

[Español](#español) | [English](#english)

---

<a name="español"></a>
## Inicio Rápido (Español)

Este proyecto fue generado usando **Bedrock Agent Express**. Sigue estos pasos para comenzar:

1. **Configurar el entorno**:
   Si elegiste crear el entorno virtual durante la generación, actívalo:
   ```bash
   source .venv/bin/activate
   ```
   Si no, instálalo manualmente:
   ```bash
   uv sync
   source .venv/bin/activate
   ```

2. **Configurar variables de entorno**:
   Copia el archivo `.env.example` a `.env` y completa tus credenciales de AWS:
   ```bash
   cp .env.example .env
   ```

3. **Ejecutar Despliegue**:
   ```bash
   python main.py
   ```

### Estructura del Proyecto
- `sdk/`: Contiene el motor de despliegue. No modificar a menos que sea necesario.
- `tools/`: Agrega aquí tus archivos `.py` con funciones decoradas con `@tool`.
- `instruction_agent.txt`: Define aquí las instrucciones del sistema para tu agente.
- `main.py`: Punto de entrada para configurar y lanzar tu agente.

---

<a name="english"></a>
## Quick Start (English)

This project was generated using **Bedrock Agent Express**. Follow these steps to get started:

1. **Environment Setup**:
   If you chose to create a virtual environment during generation, activate it:
   ```bash
   source .venv/bin/activate
   ```
   Otherwise, install it manually:
   ```bash
   uv sync
   source .venv/bin/activate
   ```

2. **Environment Variables**:
   Copy `.env.example` to `.env` and fill in your AWS credentials:
   ```bash
   cp .env.example .env
   ```

3. **Run Deployment**:
   ```bash
   python main.py
   ```

### Project Structure
- `sdk/`: Contains the deployment runtime. Do not modify unless necessary.
- `tools/`: Add your `.py` files here with functions decorated with `@tool`.
- `instruction_agent.txt`: Define your agent's system instructions here.
- `main.py`: Entry point to configure and launch your agent.

---

## Despliegue Directo / Direct Deployment

Este proyecto utiliza el SDK de **Bedrock Agent Express** para un despliegue sin fricciones. Por defecto, implementa un agente basado en la librería **Strands**. Al ejecutar `main.py`, el framework se encarga automáticamente de:
- Crear el repositorio en ECR.
- Construir y subir la imagen de Docker.
- Configurar el Agente en Amazon Bedrock.
- Gestionar Roles de IAM y Memoria (si está habilitada).
