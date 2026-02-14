import os
import sys

# Ensure SDK is in path
sys.path.append(os.path.join(os.getcwd(), "sdk"))

from deploy_runtime import DeployAgentCoreRuntime

def main():
    # Configuration
    AGENT_NAME = "TestEasyLibraryLTM"
    MODEL_ID = "us.amazon.nova-2-lite-v1:0"
    TOOLS_PATH = "./tools" # Using existing tools path for testing
    
    # Initialize the runtime builder
    deployer = DeployAgentCoreRuntime(
        agent_name=AGENT_NAME,
        model_id=MODEL_ID,
        tools_path=TOOLS_PATH,
        instruction="./instruction_agent.txt", # Example using file path
        memory_type="LTM",
        enable_memory=True,
        region="us-east-1",
        permissions=[
            "dynamodb:PutItem",
            "dynamodb:GetItem",
            "dynamodb:UpdateItem",
            "dynamodb:DeleteItem",
            "dynamodb:Query",
            "dynamodb:Scan"
        ]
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
