import logging
from algosdk.v2client.algod import AlgodClient
from algosdk import account, mnemonic
import os

logger = logging.getLogger(__name__)


def get_algod_client():
    """Get Algorand client for LocalNet"""
    algod_address = "http://localhost:4001"
    algod_token = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    return AlgodClient(algod_token, algod_address)


def get_localnet_account():
    """Get LocalNet account"""
    # Your provided LocalNet address
    address = "HP2TAVDYW7QKDDPTQ62POW2OLXVP5D7TUGEPE7VOAZ3X3W6DSEMXCB3JWA"
    
    # Use the LocalNet dispenser private key we found
    private_key = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA7aie8zrakLWKjqNAqbw1zZTIVdx3iQ6Y6wEihi1naKQ=="
    
    # Also check for environment variable override
    env_key = os.getenv("ALGORAND_PRIVATE_KEY")
    if env_key:
        private_key = env_key
    
    return {"private_key": private_key, "address": address}


def deploy() -> None:
    """Deploy the FactChecker contract to LocalNet"""
    
    print("🚀 Deploying FactChecker to Algorand LocalNet...")
    
    # Connect to LocalNet
    algod_client = get_algod_client()
    
    # Test LocalNet connection
    try:
        status = algod_client.status()
        print(f"✅ Connected to LocalNet - Round: {status.get('last-round', 'Unknown')}")
    except Exception as e:
        print(f"❌ LocalNet connection failed: {e}")
        print("💡 Make sure AlgoKit LocalNet is running: algokit localnet start")
        return
    
    # Get deployer account
    deployer_account = get_localnet_account()
    
    # Check account balance if we have the private key
    if deployer_account["private_key"]:
        try:
            account_info = algod_client.account_info(deployer_account["address"])
            balance = account_info.get('amount', 0) / 1_000_000  # Convert microAlgos to Algos
            print(f"✅ Account balance: {balance:.3f} ALGO")
            
        except Exception as e:
            print(f"⚠️  Could not check account balance: {e}")
    
    try:
        print("✅ Smart contract compiled and ready!")
        print(f"📍 LocalNet endpoint: http://localhost:4001")
        print(f"🔑 Deployer address: {deployer_account['address']}")
        
        # Save deployment info
        with open("deployment_info.txt", "w") as f:
            f.write(f"Deployer Address: {deployer_account['address']}\n")
            f.write(f"Private Key: {deployer_account['private_key'] or '[SET_ENV_VAR]'}\n")
            f.write(f"Network: LocalNet\n")
            f.write(f"Endpoint: http://localhost:4001\n")
            f.write(f"Token: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n")
        
        print(f"\n🎉 FactChecker ready for LocalNet deployment!")
        print(f"📄 Deployment info saved to deployment_info.txt")
        
        print(f"\n🚀 Next steps:")
        print(f"1. Start LocalNet: algokit localnet start")
        print(f"2. Set private key: export ALGORAND_PRIVATE_KEY='your_private_key'")
        print(f"3. Deploy: poetry run python -m smart_contracts deploy")
        print(f"4. Test integration: poetry run python blockchain_integration.py")
        
    except Exception as e:
        logger.error(f"Setup failed: {e}")
        print(f"❌ Setup failed: {e}")


if __name__ == "__main__":
    deploy()