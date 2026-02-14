import os
import shutil
import ast
import hashlib
import json
import logging
import sys
from typing import List, Optional
import boto3
from botocore.exceptions import ClientError
from bedrock_agentcore_starter_toolkit import Runtime
from bedrock_agentcore_starter_toolkit.operations.memory.manager import MemoryManager
from bedrock_agentcore_starter_toolkit.operations.memory.models.strategies import SummaryStrategy, UserPreferenceStrategy, SemanticStrategy

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DeployAgentCoreRuntime")

class DeployAgentCoreRuntime:
    """Runtime deployment manager for Bedrock Agent Core.

    Gestor de despliegue en tiempo de ejecución para Bedrock Agent Core.
    
    This class handles the end-to-end deployment process of an agent, including
    provisioning Bedrock Memory (STM/LTM), discovering and injecting tools,
    generating the agent entrypoint code, and launching the infrastructure.

    Esta clase maneja el proceso de despliegue de punta a punta de un agente,
    incluyendo el aprovisionamiento de Bedrock Memory (STM/LTM), el descubrimiento
    e inyección de herramientas, la generación del código de entrada del agente
    y el lanzamiento de la infraestructura.
    """

    def __init__(self, 
                 agent_name: str, 
                 model_id: str, 
                 tools_path: str,
                 instruction: str,
                 enable_memory: bool = True, 
                 memory_type: Optional[str] = None,
                 region: str = "us-east-1",
                 project_name: str = "AgentProject",
                 permissions: Optional[List[str]] = None,
                 resources_permissions: Optional[List[str]] = None):
        """Initialize the deployment runtime.

        Inicializa el tiempo de ejecución del despliegue.

        Args:
            agent_name (str): The unique name of the agent. Used for naming resources. /
                Nombre único del agente. Se usa para nombrar los recursos.
            model_id (str): The AWS Bedrock model ID to use. /
                ID del modelo de AWS Bedrock a utilizar.
            tools_path (str): Path to the directory containing python files with @tool decorated functions. /
                Ruta al directorio que contiene archivos python con funciones decoradas con @tool.
            instruction (str): The system prompt for the agent. Can be a string or a file path. /
                Instrucciones del sistema para el agente. Puede ser un string o una ruta de archivo.
            enable_memory (bool, optional): Whether to provision and use Bedrock Memory. /
                Si se debe aprovisionar y usar Bedrock Memory. Defaults to True.
            memory_type (str, optional): The type of memory to deploy ("STM" or "LTM"). /
                El tipo de memoria a desplegar ("STM" o "LTM").
            region (str, optional): AWS Region to deploy to. /
                Región de AWS donde desplegar. Defaults to "us-east-1".
            project_name (str, optional): Name of the project for grouping resources. /
                Nombre del proyecto para agrupar recursos. Defaults to "AgentProject".
            permissions (List[str], optional): List of IAM permissions to attach to the agent. /
                Lista de permisos IAM para adjuntar al agente.
            resources_permissions (List[str], optional): List of resource ARNs for the permissions. /
                Lista de ARNs de recursos para los permisos. Defaults to ["*"].
        
        Raises:
            ValueError: If memory_type is provided when enable_memory is False. /
                Si se proporciona memory_type cuando enable_memory es False.
            ValueError: If resources_permissions is provided without permissions. /
                Si se proporciona resources_permissions sin permissions.
        """
        
        if not enable_memory and memory_type is not None:
            raise ValueError("Invalid configuration: 'memory_type' cannot be specified when 'enable_memory' is False.")
        
        if enable_memory and memory_type is None:
            memory_type = "STM"
        
        if resources_permissions and not permissions:
            raise ValueError("Invalid configuration: 'resources_permissions' cannot be specified without 'permissions'.")

        self.agent_name = agent_name
        self.model_id = model_id
        self.tools_path = os.path.abspath(tools_path)
        self.instruction = instruction
        self.enable_memory = enable_memory
        self.memory_type = memory_type
        self.region = region
        self.project_name = project_name
        self.permissions = permissions
        self.resources_permissions = resources_permissions if resources_permissions else ["*"]
        
        self.memory_id = None
        self.memory_name = f"{self.agent_name}_memory"
        self.agent_id = None  # Set after launch
        
        # Internal paths
        self.base_dir = os.getcwd()
        self.deploy_dir = os.path.join(self.base_dir, ".agent_build")
        self.runtime_dir = os.path.join(self.deploy_dir, "runtime")
        self.runtime_tools_dir = os.path.join(self.runtime_dir, "tools")

    def deploy(self):
        """Orchestrates the entire deployment process.

        Orquesta todo el proceso de despliegue.
        """
        logger.info(f"Starting deployment for agent: {self.agent_name}")
        
        # 1. Prepare Runtime Files (Copy tools, Generate Code, Validate)
        self._prepare_runtime_files()

        # 2. Setup Memory if enabled
        if self.enable_memory:
            self._deploy_memory()
            
        # 3. Launch Infrastructure
        self._launch_infrastructure()
        
        # 4. Apply custom IAM permissions if specified
        if self.permissions:
            self._custom_policy()
        
        # 5. Cleanup build artifacts
        self._cleanup_build_directory()

    def _deploy_memory(self):
        """Deploys or retrieves the Bedrock Memory resource.

        Despliega o recupera el recurso Bedrock Memory.
        """
        logger.info("Initializing Memory deployment...")
        memory_client = MemoryManager(region_name=self.region)
        
        strategies = []
        if self.memory_type == "LTM":
            logger.info("Configuring Long Term Memory (LTM) strategies...")
            strategies = [
                SemanticStrategy(
                   name=f"{self.agent_name}SemanticFacts",
                   namespaces=["/users/{actorId}/facts"]
                ),
                SummaryStrategy(
                    name=f"{self.agent_name}Summarizer",
                    namespaces=["/summaries/{actorId}/{sessionId}"]
                ),
                UserPreferenceStrategy(
                    name=f"{self.agent_name}PreferenceLearner", 
                    namespaces=["/users/{actorId}/preferences"]
                )
            ]
        else: # STM or default
            logger.info("Configuring Short Term Memory (STM) strategies...")
            # STM typically implies just session context, but based on previous code we keep at least summarizer?
            # User said "deploy only strategies that are for short term memory".
            # Usually strict STM is NO extra strategies (just raw session), but Summary is often useful.
            # However, if LTM adds Semantic + UserPreference + Summary, maybe STM is JUST Summary?
            # Or maybe STM is empty list (relying on raw session history)?
            # The prompt implies "LTM = 3 strategies", "STM = the other".
            # The "other" from the original code was Summary + UserPreference.
            # But "UserPreference" is definitely LTM.
            # So for STM, I will stick to just SummaryStrategy or maybe empty if requested.
            # Let's assume STM = SummaryStrategy for now as a safe "short term" context aid.
            strategies = [
                SummaryStrategy(
                    name=f"{self.agent_name}Summarizer",
                    namespaces=["/summaries/{actorId}/{sessionId}"]
                )
            ]

        try:
            memory = memory_client.get_or_create_memory(
                name=self.memory_name,
                description=f"Memory for {self.agent_name} ({self.memory_type})",
                strategies=strategies
            )
            self.memory_id = memory['id']
            logger.info(f"Memory successfully configured. ID: {self.memory_id}")
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'ValidationException' and "already exists" in str(e):
                logger.info("Memory already exists. Retrieving ID...")
                memories = memory_client.list_memories()
                self.memory_id = next((m['id'] for m in memories if m['id'].startswith(self.memory_name)), None)
                if self.memory_id:
                     logger.info(f"Retrieved existing Memory ID: {self.memory_id}")
                else:
                    logger.error("Could not find ID for existing memory.")
                    raise
            else:
                logger.error(f"Failed to deploy memory: {e}")
                raise

    def _prepare_runtime_files(self):
        """Prepares the deployment directory with tools and generated entrypoint.

        Prepara el directorio de despliegue con las herramientas y el punto de entrada generado.
        """
        logger.info("Preparing runtime files and tools...")
        
        # Ensure directories exist
        os.makedirs(self.runtime_tools_dir, exist_ok=True)
        
        # Handle Instruction (Prompt)
        prompt_path = os.path.join(self.runtime_dir, "prompt.txt")
        if os.path.isfile(self.instruction):
            logger.info(f"Copying instruction from file: {self.instruction}")
            shutil.copy2(self.instruction, prompt_path)
        else:
            logger.info("Writing instruction string to prompt.txt")
            with open(prompt_path, "w", encoding="utf-8") as f:
                f.write(self.instruction)
        
        # Copy tools from source to runtime/tools
        start_imports = []
        tool_functions = []
        
        # Scan and copy tools
        if os.path.exists(self.tools_path):
            for filename in os.listdir(self.tools_path):
                if filename.endswith(".py") and filename != "__init__.py":
                    src_file = os.path.join(self.tools_path, filename)
                    dst_file = os.path.join(self.runtime_tools_dir, filename)
                    src_abs = os.path.abspath(src_file)
                    dst_abs = os.path.abspath(dst_file)
                    if src_abs != dst_abs:
                        shutil.copy2(src_file, dst_file)
                    
                    # Analyze file for @tool decorators
                    module_name = filename[:-3]
                    try:
                        found_tools = self._find_tools_in_file(src_file)
                    except ValueError as e:
                        logger.error(f"Tool validation failed in {filename}: {e}")
                        raise
                    
                    for tool_info in found_tools:
                        name = tool_info['name']
                        class_name = tool_info.get('class')
                        
                        if class_name:
                            # Import the class, usage is Class.method
                            # We import the Class, but to avoid duplication we check if import exists
                            import_stmt = f"from tools.{module_name} import {class_name}"
                            if import_stmt not in start_imports:
                                start_imports.append(import_stmt)
                            tool_functions.append(f"{class_name}.{name}")
                        else:
                            start_imports.append(f"from tools.{module_name} import {name}")
                            tool_functions.append(name)
        else:
            logger.warning(f"Tools path {self.tools_path} does not exist!")

        # Also copy 'strands_tools' retrieve if needed, usually it's a library import
        tool_functions.insert(0, "retrieve") # core strands tool
        start_imports.insert(0, "from strands_tools import retrieve")

        # Generate strands_agent.py
        self._generate_entrypoint(start_imports, tool_functions)
        
        # Create empty __init__.py in tools if needed
        with open(os.path.join(self.runtime_tools_dir, "__init__.py"), 'w') as f:
            pass

    def _find_tools_in_file(self, filepath: str) -> List[dict]:
        """Parses a python file to find function names decorated with @tool.

        Analiza un archivo python para encontrar nombres de funciones decoradas con @tool.

        Args:
            filepath (str): The path to the python file to analyze. / 
                La ruta al archivo python a analizar.

        Returns:
            List[dict]: A list of discovered tools with their names and classes. /
                Una lista de herramientas descubiertas con sus nombres y clases.

        Raises:
            ValueError: If any public function/method is NOT decorated. /
                Si alguna función o método público NO está decorado.
        """
        tools = []
        undecorated = []
        
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read())
                
            for node in tree.body:
                if isinstance(node, ast.FunctionDef):
                    if not node.name.startswith("_"):
                        if self._is_decorated_tool(node):
                            tools.append({'name': node.name, 'class': None})
                        else:
                            undecorated.append(node.name)
                            
                elif isinstance(node, ast.ClassDef):
                    if not node.name.startswith("_"):
                        for item in node.body:
                            if isinstance(item, ast.FunctionDef):
                                if not item.name.startswith("_") and item.name != "__init__":
                                    if self._is_decorated_tool(item):
                                        tools.append({'name': item.name, 'class': node.name})
                                    else:
                                        undecorated.append(f"{node.name}.{item.name}")
            
            if undecorated:
                 raise ValueError(f"The following public functions/methods are missing @tool decorator: {undecorated}")

        except Exception as e:
            if isinstance(e, ValueError):
                raise
            logger.warning(f"Failed to parse {filepath} for tools: {e}")
            
        return tools

    def _is_decorated_tool(self, node: ast.FunctionDef) -> bool:
        """Helper to check if a node has the @tool decorator.

        Ayudante para verificar si un nodo tiene el decorador @tool.

        Args:
            node (ast.FunctionDef): The AST node to check. / El nodo AST a verificar.

        Returns:
            bool: True if decorated, False otherwise. / True si está decorado, False de lo contrario.
        """
        for decorator in node.decorator_list:
            # Check for @tool or @strands.tool
            if isinstance(decorator, ast.Call):
                if isinstance(decorator.func, ast.Name) and decorator.func.id == 'tool':
                    return True
                elif isinstance(decorator.func, ast.Attribute) and decorator.func.attr == 'tool':
                    return True
        return False

    def _generate_entrypoint(self, imports: List[str], tools_list: List[str]):
        """Generates the main entrypoint file (strands_agent.py).

        Genera el archivo principal de punto de entrada (strands_agent.py).

        Args:
            imports (List[str]): List of import statements to include. /
                Lista de sentencias de importación a incluir.
            tools_list (List[str]): List of tool function names. /
                Lista de nombres de funciones de herramientas.
        """
        tools_list_str = "[" + ", ".join(tools_list) + "]"
        imports_str = "\n".join(imports)
        
        # Memory-specific imports and setup
        memory_imports = ""
        memory_setup = ""
        session_manager_init = "session_manager = None" # Default to None/Stateless
        
        if self.enable_memory:
            memory_imports = """
            from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
            from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager"""
            
            # Logic to configure retrieval based on type
            retrieval_logic = ""
            if self.memory_type == "LTM":
                retrieval_logic = """
            f"/users/{actor_id}/preferences": RetrievalConfig(top_k=5, relevance_score=0.7),
            f"/users/{actor_id}/facts": RetrievalConfig(top_k=5, relevance_score=0.7),"""

            memory_setup = f"""
                        # Memory Configuration
                        # 'session_id' is expected to be provided by the infrastructure/payload
                        session_id = payload.get("sessionId") or getattr(context, "session_id", None)
                        actor_id = payload.get("userId", session_id) # Default actor to session_id if not present
                        
                        if not session_id:
                            logger.warning("No sessionId found in payload/context. Memory persistence may degrade.")
                            session_id = "default_session"
                            actor_id = "default_user"

                        config = AgentCoreMemoryConfig(
                            memory_id=MEMORY_ID,
                            session_id=session_id,
                            actor_id=actor_id,
                            retrieval_config={{
                                f"/summaries/{{actor_id}}/{{session_id}}": RetrievalConfig(top_k=5, relevance_score=0.5),{retrieval_logic}
                            }}
                        )
                        
                        session_manager = AgentCoreMemorySessionManager(config, region_name=REGION)
                    """
            session_manager_init = "" # Handled in setup block

        content = f"""
            from strands import Agent
            from bedrock_agentcore.runtime import BedrockAgentCoreApp
            from strands.models import BedrockModel
            {memory_imports}
            import os
            import logging

            # Dynamic Imports
            {imports_str}

            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
            )
            logger = logging.getLogger("runtime-memory-agent")

            app = BedrockAgentCoreApp()

            MODEL_ID = os.getenv('MODEL_ID')
            MEMORY_ID = os.getenv('MEMORY_ID')
            REGION = os.getenv('AWS_REGION')
            GUARDRAIL_ID = os.getenv('GUARDRAIL_ID',"")

            @app.entrypoint
            def runtime_memory_agent(payload, context):
                logger.info(f"Received payload: {{payload}}")
                
                user_input = payload.get("input") or payload.get("prompt")
                
                if not user_input:
                    logger.error(f"Missing input in payload. Keys found: {{list(payload.keys())}}")
                    return "ERROR: Missing input"

                {memory_setup}
                {session_manager_init}
                
                model = BedrockModel(
                    model_id=MODEL_ID,
                    guardrail_id=GUARDRAIL_ID, 
                    guardrail_trace="enabled"
                )
                
                # Check for system prompt file or use default
                system_prompt_path = "./prompt.txt"
                if os.path.exists(system_prompt_path):
                    with open(system_prompt_path, "r", encoding="utf-8") as f:
                        system_prompt = f.read()
                else:
                    system_prompt = "You are a helpful agent."

                agent = Agent(
                    model=model,
                    tools={tools_list_str},
                    session_manager=session_manager,
                    system_prompt=system_prompt
                )
                
                response = agent(user_input)
                return response.message['content'][0]['text']

            if __name__ == "__main__":
                app.run()
            """
        target_path = os.path.join(self.runtime_dir, "strands_agent.py")
        with open(target_path, "w") as f:
            f.write(content)
        logger.info(f"Generated entrypoint at {target_path}")

    def _launch_infrastructure(self):
        """Configures and launches the Bedrock Agent infrastructure.

        Configura y lanza la infraestructura del Agente Bedrock.
        """
        logger.info("Launching Bedrock Agent Infrastructure...")
        
        # We now run from the root directory
        logger.info(f"Running from: {os.getcwd()}")
        
        agentcore_runtime = Runtime()
        
        # Configure Runtime
        agentcore_runtime.configure(
            entrypoint=".agent_build/runtime/strands_agent.py",
            auto_create_execution_role=True,
            auto_create_ecr=True,
            requirements_file="pyproject.toml",
            region=self.region,
            agent_name=self.agent_name,
            memory_mode='STM_AND_LTM',
        )
        
        # Prepare Environment Variables
        env_vars = {
            "MODEL_ID": self.model_id,
            "AWS_REGION": self.region,
            "AGENT_NAME": self.agent_name,
        }
        
        if self.memory_id:
            env_vars["MEMORY_ID"] = self.memory_id
            
        # Launch
        result = agentcore_runtime.launch(
            auto_update_on_conflict=True,
            env_vars=env_vars
        )
        logger.info(f"Launch Result: {result}")
        
        # Store agent_id for role detection
        self.agent_id = getattr(result, 'agent_id', None)
        logger.info(f"Agent ID stored: {self.agent_id}")

    def _find_execution_role(self) -> Optional[str]:
        """Finds the execution role name for the deployed agent.

        Encuentra el nombre del rol de ejecución para el agente desplegado.

        Returns:
            Optional[str]: The role name if found, None otherwise. /
                El nombre del rol si se encuentra, None de lo contrario.
        """
        # Strategy 1: Deterministic role name (matches starter toolkit algorithm)
        deterministic_suffix = hashlib.sha256(self.agent_name.encode()).hexdigest()[:10].lower()
        computed_role_name = f"AmazonBedrockAgentCoreSDKRuntime-{self.region}-{deterministic_suffix}"
        
        try:
            iam = boto3.client("iam", region_name=self.region)
            iam.get_role(RoleName=computed_role_name)
            logger.info(f"Found execution role via deterministic name: {computed_role_name}")
            return computed_role_name
        except Exception as e:
            logger.debug(f"Deterministic role '{computed_role_name}' not found: {e}")
        
        # Strategy 3: Fallback - search IAM roles by agent name
        try:
            search_terms = [self.agent_name.lower()]
            if self.agent_id:
                search_terms.append(self.agent_id.lower())
            
            paginator = iam.get_paginator('list_roles')
            for page in paginator.paginate():
                for role in page['Roles']:
                    rname = role['RoleName']
                    if any(term in rname.lower() for term in search_terms):
                        logger.info(f"Found execution role via IAM name match: {rname}")
                        return rname
        except Exception as e:
            logger.debug(f"IAM role search failed: {e}")
        
        logger.warning(f"Could not find execution role for agent {self.agent_name}.")
        return None

    def _grant_bedrock_permissions(self):
        """Attaches necessary Bedrock permissions to the agent's execution role.

        Adjunta los permisos necesarios de Bedrock al rol de ejecución del agente.
        """
        logger.info("Granting Bedrock permissions to execution role...")
        
        found_role_name = self._find_execution_role()
        
        if found_role_name:
            try:
                iam = boto3.client("iam", region_name=self.region)
                policy_name = "BedrockRuntimeAccess"
                policy_doc = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Sid": "AllowBedrockInvocation",
                            "Effect": "Allow",
                            "Action": [
                                "bedrock:InvokeModel",
                                "bedrock:InvokeModelWithResponseStream",
                                "bedrock:Retrieve",
                                "bedrock:RetrieveAndGenerate"
                            ],
                            "Resource": "*" 
                        }
                    ]
                }
                
                iam.put_role_policy(
                    RoleName=found_role_name,
                    PolicyName=policy_name,
                    PolicyDocument=json.dumps(policy_doc)
                )
                logger.info(f"Successfully attached {policy_name} to {found_role_name}")
            except Exception as e:
                logger.error(f"Failed to attach Bedrock permissions: {e}")
        else:
            logger.warning("Skipping Bedrock permissions - execution role not found.")
    
    def _cleanup_build_directory(self):
        """Removes the build directory after successful deployment.

        Elimina el directorio de construcción después de un despliegue exitoso.
        """
        try:
            if os.path.exists(self.deploy_dir):
                shutil.rmtree(self.deploy_dir)
                logger.info(f"Successfully cleaned up build directory: {self.deploy_dir}")
        except Exception as e:
            logger.warning(f"Failed to cleanup build directory: {e}")
    
    def _custom_policy(self):
        """Attaches custom IAM permissions to the agent's execution role.

        Adjunta permisos IAM personalizados al rol de ejecución del agente.
        """
        logger.info("Applying custom IAM permissions to execution role...")
        
        found_role_name = self._find_execution_role()
        
        if found_role_name:
            try:
                iam = boto3.client("iam", region_name=self.region)
                policy_name = "CustomAgentPermissions"
                policy_doc = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Sid": "CustomPermissions",
                            "Effect": "Allow",
                            "Action": self.permissions,
                            "Resource": self.resources_permissions
                        }
                    ]
                }
                
                iam.put_role_policy(
                    RoleName=found_role_name,
                    PolicyName=policy_name,
                    PolicyDocument=json.dumps(policy_doc)
                )
                logger.info(f"Successfully attached {policy_name} with {len(self.permissions)} permissions to {found_role_name}")
            except Exception as e:
                logger.error(f"Failed to apply custom permissions: {e}")
        else:
            logger.warning("Skipping custom permissions - execution role not found.")
