#!/usr/bin/env python3

import logging
import time
from pathlib import Path

from algokit_utils import (
    ApplicationClient,
    ApplicationSpecification,
)
from algosdk.v2client.algod import AlgodClient
from algosdk import account, mnemonic
from algosdk.transaction import PaymentTxn, wait_for_confirmation
from algosdk.atomic_transaction_composer import AccountTransactionSigner

logger = logging.getLogger(__name__)


def get_algod_client():
    """Get AlgodClient configured for LocalNet"""
    # LocalNet default configuration
    algod_address = "http://localhost:4001"
    algod_token = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    return AlgodClient(algod_token, algod_address)


def wait_for_algod(algod_client: AlgodClient, timeout_seconds: int = 30):
    """Wait until algod responds to status() or raise after timeout."""
    start = time.time()
    last_err = None
    while time.time() - start < timeout_seconds:
        try:
            status = algod_client.status()
            logger.info(f"Connected to LocalNet, round: {status['last-round']}")
            return status
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1)
    raise RuntimeError(f"Unable to reach algod within {timeout_seconds}s: {last_err}")


def get_deployer_account(algod_client):
    """Get the funded LocalNet account"""
    # Use the correct LocalNet account with funds
    address = "A6XW436GXDMCPQEBMK7KBC4PW74OV4V5KCNVYA6VJ6FV4SRARD5YMZDIBI"
    private_key = "lLH9ohfyiA5OUk9vvdLPaM9Sx13XeDERsiIoM0Lnd6cHr25vxrjYJ8CBYr6gi4+3+OryvVCbXAPVT4teSiCI+w=="
    
    # Check account balance
    try:
        account_info = algod_client.account_info(address)
        balance = account_info.get('amount', 0) / 1_000_000
        logger.info(f"Using funded LocalNet account {address} with {balance:.3f} Algos")
    except Exception as e:
        logger.warning(f"Could not check account balance: {e}")
    
    return {
        "address": address,
        "private_key": private_key,
    }


def deploy(algod_client: AlgodClient, deployer_account) -> int:
    """Deploy FactChecker contract and return app ID"""
    
    # Import the FactChecker client directly
    from smart_contracts.artifacts.fact_checker.fact_checker_client import FactCheckerFactory
    from algokit_utils import AlgorandClient
    from algosdk.v2client import indexer
    
    # Create indexer client for LocalNet
    indexer_address = "http://localhost:8980"
    indexer_token = ""
    indexer_client = indexer.IndexerClient(indexer_token, indexer_address)
    
    # Create AlgorandClient wrapper with both algod and indexer
    algorand = AlgorandClient.from_clients(algod_client, indexer_client)
    
    # Create factory with your account as default signer
    from algosdk.atomic_transaction_composer import AccountTransactionSigner
    signer = AccountTransactionSigner(deployer_account["private_key"])
    
    factory = FactCheckerFactory(
        algorand=algorand,
        default_sender=deployer_account["address"],
        default_signer=signer,
    )
    
    # Deploy the application
    client, deploy_response = factory.deploy(
        on_schema_break="replace",
        on_update="update",
    )
    
    app_id = client.app_id
    logger.info(f"FactChecker deployed with app ID: {app_id}")
    
    # Test the deployment with a simple call
    try:
        result = client.send.get_contract_info()
        logger.info(f"Contract info: {result.return_value}")
    except Exception as e:  # noqa: BLE001
        logger.warning(f"Test call failed: {e}")
    
    return app_id


def main() -> None:
    """Main deployment function"""
    logging.basicConfig(level=logging.INFO)
    
    try:
        # Connect to LocalNet
        algod_client = get_algod_client()
        
        # Wait for algod to be ready
        wait_for_algod(algod_client)
        
        # Get deployer account
        deployer = get_deployer_account(algod_client)
        
        # Deploy the contract
        app_id = deploy(algod_client, deployer)
        
        print(f"\nFactChecker dApp deployed successfully!")
        print(f"App ID: {app_id}")
        print("Network: LocalNet")
        print(f"Deployer Address: {deployer['address']}")
        print("\nUse 'algokit explore' to interact with your dApp!")
        print(f"Or visit: http://localhost:4001/v2/applications/{app_id}")
        
    except Exception as e:  # noqa: BLE001
        logger.error(f"Deployment failed: {e}")
        raise


if __name__ == "__main__":
    main()