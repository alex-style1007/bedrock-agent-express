# Bedrock Agent Express

**EN:** Fastest SDK for Amazon Bedrock Agents. Automates IAM, ECR, and Memory for zero-config, production-ready deployments in seconds.
**ES:** SDK ultra rápido para Agentes de Bedrock. Automatiza IAM, ECR y memoria para despliegues a producción en segundos sin configuración adicional.

[Español](#español) | [English](#english)

---

## Beneficios / Key Benefits

- **Despliegue Instantáneo / Instant Deployment**: Elimina la necesidad de escribir cientos de líneas de CloudFormation o Terraform. / No need for hundreds of lines of IaC code.
- **Abstracción Total / Full Abstraction**: El SDK gestiona Roles de IAM, ECR y políticas por ti. / The SDK handles IAM Roles, ECR, and policies for you.
- **Potencia de Bedrock AgentCore / Powered by Bedrock**: Usa el runtime oficial con una capa de simplicidad superior. / Leverage the official runtime with a superior simplicity layer.
- **Motor Strands por Defecto / Strands Engine by Default**: Implementa agentes utilizando la librería `strands` para una gestión de lógica y herramientas simplificada. / Implements agents using the `strands` library for simplified logic and tool management.
- **Producción en Segundos / Production-Ready**: De código local a un agente en la nube con un solo comando. / From local code to a cloud agent in seconds.

---

## Simplicidad de Despliegue / Deployment Simplicity

A diferencia de los métodos tradicionales de AWS que requieren plantillas de **CloudFormation**, **Terraform** o scripts de **AWS CLI** extensos, este SDK permite un despliegue directo y sin fricciones:
- **Un solo paso**: Solo necesitas ejecutar `python main.py`.
- **Configuración Automática**: El SDK crea el repositorio ECR, sube la imagen, configura el Agente en Bedrock y asigna los permisos necesarios sin intervención manual.
- **Iteración Rápida**: Puedes cambiar el modelo o las instrucciones y volver a desplegar en segundos.

Unlike traditional AWS methods requiring **CloudFormation**, **Terraform**, or extensive **AWS CLI** scripts, this SDK enables a smooth and direct deployment:
- **One-Step Process**: Simply run `python main.py`.
- **Auto-Provisioning**: The SDK handles ECR creation, image push, Agent setup, and IAM permissions automatically.
- **Fast Iteration**: Change your model or instructions and redeploy in seconds.

---

## Arquitectura / Architecture

```mermaid
graph TD
    subgraph Local ["Local (Developer)"]
        A[main.py] --> B[DeployAgentCoreRuntime]
        T[tools/*] -.-> B
    end

    subgraph AWS ["AWS Cloud"]
        B --> |1. Push Source| CB[Amazon CodeBuild]
        CB --> |2. Build & Push Image| ECR[Amazon ECR]
        B --> |3. Deploy Agent| AC[Bedrock AgentCore]
        ECR --> |Pull Image| AC
        
        B --> |4. Provision| MEM[Bedrock Memory]
        AC -.-> |Use| MEM
        
        B --> |5. Configure| IAM[IAM Roles & Policies]
        AC -.-> |Assumes| IAM
        
        B --> |6. Enable| OBS[CloudWatch & X-Ray]
        AC -.-> |Telemetry| OBS
    end

    style Local fill:#f9f,stroke:#333,stroke-width:2px
    style AWS fill:#fff,stroke:#eb5e28,stroke-width:2px
```

---

<a name="español"></a>
## Inicio Rápido con Cookiecutter (Español)

La forma más sencilla de empezar un nuevo proyecto es utilizando nuestra plantilla. Esta configurará automáticamente la estructura de carpetas, el SDK y el entorno virtual.

### Requisitos Previos
- Tener `uv` instalado (`pip install uv`).
- Tener `cookiecutter` instalado (`uv tool install cookiecutter`).

### Crear un nuevo proyecto
Ejecuta el comando directamente desde GitHub:
```bash
cookiecutter https://github.com/alex-style1007/bedrock-agent-express.git --directory="cookiecutter-agent-template"
```
O si tienes el repositorio localmente:
```bash
cookiecutter cookiecutter-agent-template/
```
3. Al finalizar, la plantilla te dará un comando para entrar y activar tu entorno:
   ```bash
   cd "tu-proyecto" && source .venv/bin/activate
   ```

---

## El SDK: DeployAgentCoreRuntime

El SDK centraliza la lógica compleja de Bedrock AgentCore en una única clase parametrizada. Por defecto, genera un agente basado en la librería **Strands**, encargándose de:
- **Gestión de Memoria**: Provisión automática de memoria STM (Short Term) o LTM (Long Term).
- **Inyección de Herramientas**: Descubre y registra automáticamente funciones decoradas con `@tool`.
- **Infraestructura**: Despliega el agente, crea roles de IAM y configura observabilidad.

### Parámetros del Constructor

| Parámetro | Requerido | Descripción |
| :--- | :---: | :--- |
| `agent_name` | Sí | Nombre único para el agente y sus recursos asociados. |
| `model_id` | Sí | ID del modelo de Bedrock (ej: Claude 3.5 Sonnet, Nova Lite). |
| `tools_path` | Sí | Carpeta donde residen los archivos `.py` con tus herramientas. |
| `instruction` | Sí | String con las instrucciones o ruta a un `.txt` con el prompt. |
| `enable_memory` | No | (Default: `True`) Activa/Desactiva el uso de Bedrock Memory. |
| `memory_type` | No | (Default: `STM`) Tipo de memoria: `"STM"` o `"LTM"`. |
| `region` | No | (Default: `us-east-1`) Región de AWS para el despliegue. |
| `permissions` | No | Lista de acciones IAM adicionales (ej: `["s3:GetObject"]`). |
| `resources_permissions` | No | (Default: `["*"]`) Recursos a los que aplican los permisos. |
| `project_name` | No | Etiqueta para agrupar recursos relacionados. |

---

## Formato de Entrada / Entrypoint Format

Una vez desplegado, el agente acepta peticiones en formato JSON a través de su endpoint. Soporta dos claves principales para el mensaje del usuario:

- **Formato Estándar**: `{"prompt": "Hola, ¿cómo puedes ayudarme?"}`
- **Formato Alternativo**: `{"input": "Hola, ¿cómo puedes ayudarme?"}`

Both `prompt` and `input` keys are valid when sending requests to the agent's runtime endpoint.

---

<a name="english"></a>
## Quick Start with Cookiecutter (English)

The easiest way to start a new project is by using our template. It will automatically set up the folder structure, the SDK, and the virtual environment.

### Prerequisites
- Have `uv` installed (`pip install uv`).
- Have `cookiecutter` installed (`uv tool install cookiecutter`).

### Create a new project
Run the command directly from GitHub:
```bash
cookiecutter https://github.com/alex-style1007/bedrock-agent-express.git --directory="cookiecutter-agent-template"
```
Or if you have the repository locally:
```bash
cookiecutter cookiecutter-agent-template/
```
3. Once finished, the template will provide a command to enter and activate your environment:
   ```bash
   cd "your-project" && source .venv/bin/activate
   ```

---

## El SDK: DeployAgentCoreRuntime

The SDK centralizes the complex logic of Bedrock AgentCore into a single parameterized class. By default, it generates an agent powered by the **Strands** library, handling:
- **Memory Management**: Automatic provisioning of STM (Short Term) or LTM (Long Term) memory.
- **Tool Injection**: Automatically discovers and registers functions decorated with `@tool`.
- **Infrastructure**: Deploys the agent, creates IAM roles, and configures observability.

### Constructor Parameters

| Parameter | Required | Description |
| :--- | :---: | :--- |
| `agent_name` | Yes | Unique name for the agent and its associated resources. |
| `model_id` | Yes | Bedrock model ID (e.g., Claude 3.5 Sonnet, Nova Lite). |
| `tools_path` | Yes | Folder where the `.py` files with your tools reside. |
| `instruction` | Yes | String with instructions or a path to a `.txt` file with the prompt. |
| `enable_memory` | No | (Default: `True`) Enables/Disables the use of Bedrock Memory. |
| `memory_type` | No | (Default: `"STM"`) Memory type: `"STM"` or `"LTM"`. |
| `region` | No | (Default: `"us-east-1"`) AWS Region for deployment. |
| `permissions` | No | List of additional IAM actions (e.g., `["s3:GetObject"]`). |
| `resources_permissions` | No | (Default: `["*"]`) Resource ARNs for the permissions. |
| `project_name` | No | Label to group related resources. |

---

## Project Structure / Estructura del Proyecto

When using the template, the following structure is generated / Al usar la plantilla, se genera la siguiente estructura:

```text
├── sdk/                  # Deployment runtime engine / Motor de despliegue
├── tools/                # Your custom tools / Tus herramientas personalizadas
├── main.py               # Deployment config & execution / Configuración y ejecución
├── instruction_agent.txt # System Prompt / Instrucciones del agente
├── .env.example          # AWS credentials template / Plantilla de credenciales
├── pyproject.toml        # Dependency management / Gestión de dependencias
└── Dockerfile            # Cloud runtime config / Configuración para la nube
```
