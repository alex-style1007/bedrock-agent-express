import os
import sys

# Ensure SDK is in path
sys.path.append(os.path.join(os.getcwd(), "sdk"))

from deploy_runtime import DeployAgentCoreRuntime

def main():
    # Configuration
    AGENT_NAME = "{{ cookiecutter.agent_name }}"
    MODEL_ID = "{{ cookiecutter.model_id }}"
    TOOLS_PATH = "{{ cookiecutter._tools_path }}"
    
    # Initialize the runtime builder
    deployer = DeployAgentCoreRuntime(
        agent_name=AGENT_NAME,
        model_id=MODEL_ID,
        tools_path=TOOLS_PATH,
        instruction="{{ cookiecutter._instruction_path }}",
        region="{{ cookiecutter.region }}",
        # Optional Parameters:
        # enable_memory=True,          # Whether to provision and use Bedrock Memory.
        # memory_type="STM",           # Type of memory: "STM" (Short Term) or "LTM" (Long Term).
        # project_name="AgentProject", # Name used for grouping resources.
        # permissions=["s3:GetObject"], # List of IAM permissions to attach to the agent.
        # resources_permissions=["*"]   # Resource ARNs for the permissions.
    )
    
    # Deploy
    try:
        deployer.deploy()
        print("Deployment completed successfully!")
    except Exception as e:
        print(f"Deployment failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
