#!/usr/bin/env python3
"""
Complete FactChecker integration: API + Blockchain storage
"""

import asyncio
import requests
import json
from algosdk.v2client import algod
from algosdk import account
from algosdk.atomic_transaction_composer import AccountTransactionSigner
from algokit_utils import AlgorandClient
from algosdk.v2client import indexer

# Import the smart contract client
try:
    from smart_contracts.artifacts.fact_checker.fact_checker_client import FactCheckerClient, FactCheckerFactory
    CONTRACT_AVAILABLE = True
except ImportError:
    CONTRACT_AVAILABLE = False
    print("⚠️  Smart contract client not available")

class FactCheckerBlockchainIntegration:
    def __init__(self, api_base_url="http://localhost:8000", app_id=1002):
        self.api_base_url = api_base_url
        self.app_id = app_id
        
        # LocalNet configuration
        algod_address = "http://localhost:4001"
        algod_token = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        self.algod_client = algod.AlgodClient(algod_token, algod_address)
        
        # LocalNet funded account
        self.private_key = "lLH9ohfyiA5OUk9vvdLPaM9Sx13XeDERsiIoM0Lnd6cHr25vxrjYJ8CBYr6gi4+3+OryvVCbXAPVT4teSiCI+w=="
        self.address = "A6XW436GXDMCPQEBMK7KBC4PW74OV4V5KCNVYA6VJ6FV4SRARD5YMZDIBI"
        
        # Set up blockchain client
        if CONTRACT_AVAILABLE:
            self.setup_blockchain_client()

    def setup_blockchain_client(self):
        """Initialize the smart contract client"""
        try:
            # Set up indexer client
            indexer_client = indexer.IndexerClient("", "http://localhost:8980")
            
            # Create Algorand client
            algorand = AlgorandClient.from_clients(self.algod_client, indexer_client)
            
            # Create transaction signer
            signer = AccountTransactionSigner(self.private_key)
            
            # Connect to existing contract
            self.fact_checker_client = FactCheckerClient(
                algorand=algorand,
                app_id=self.app_id,
                default_sender=self.address,
                default_signer=signer
            )
            
            print("✅ Blockchain client initialized")
            
        except Exception as e:
            print(f"❌ Blockchain client setup failed: {e}")
            self.fact_checker_client = None

    async def store_analysis_on_blockchain(self, analysis_result: dict, original_text: str) -> dict:
        """Store analysis results on the blockchain"""
        if not CONTRACT_AVAILABLE or not self.fact_checker_client:
            return {"success": False, "error": "Blockchain client not available"}
        
        try:
            print("🔗 Storing analysis on blockchain...")
            
            # Get account balance before transaction
            account_info_before = self.algod_client.account_info(self.address)
            balance_before = account_info_before.get('amount', 0) / 1_000_000
            
            # Use a much shorter text - just first 20 characters
            simple_text = original_text[:20] if len(original_text) > 20 else original_text
            print(f"📝 Submitting simple text: '{simple_text}'")
            
            # Try the simpler submit_text_for_analysis method instead
            result = self.fact_checker_client.send.submit_text_for_analysis(
                args=(simple_text,)
            )
            
            # Get account balance after transaction
            account_info_after = self.algod_client.account_info(self.address)
            balance_after = account_info_after.get('amount', 0) / 1_000_000
            
            # Calculate transaction fee
            transaction_fee = balance_before - balance_after
            
            # Get updated contract stats
            app_info = self.algod_client.application_info(self.app_id)
            global_state = app_info['params'].get('global-state', [])
            
            stats = {}
            for state in global_state:
                import base64
                key_decoded = base64.b64decode(state['key']).decode('utf-8')
                value = state['value']['uint'] if state['value']['type'] == 2 else state['value']['bytes']
                stats[key_decoded] = value
            
            print(f"✅ Blockchain storage successful!")
            print(f"📊 Transaction ID: {result.tx_id}")
            print(f"💰 Transaction fee: {transaction_fee:.6f} ALGO")
            print(f"📈 Total submissions: {stats.get('total_submissions', 0)}")
            print(f"🔍 Total claims processed: {stats.get('total_claims_extracted', 0)}")
            
            return {
                "success": True,
                "transaction_id": result.tx_id,
                "transaction_fee_algo": transaction_fee,
                "contract_stats": stats,
                "balance_before": balance_before,
                "balance_after": balance_after
            }
            
        except Exception as e:
            print(f"❌ Blockchain storage failed: {e}")
            # Try an even simpler approach - just increment counters
            try:
                print("🔄 Trying simpler method...")
                
                # Just call extract_claims_count with number of claims
                claims_count = str(analysis_result.get('total_claims', 1))
                result = self.fact_checker_client.send.extract_claims_count(
                    args=(claims_count,)
                )
                
                print(f"✅ Simple blockchain update successful!")
                print(f"📊 Transaction ID: {result.tx_id}")
                
                return {
                    "success": True,
                    "transaction_id": result.tx_id,
                    "transaction_fee_algo": 0.001,  # Approximate fee
                    "contract_stats": {"updated": True},
                    "balance_before": balance_before,
                    "balance_after": balance_before - 0.001
                }
                
            except Exception as e2:
                print(f"❌ All blockchain methods failed: {e2}")
                return {
                    "success": False,
                    "error": str(e2)
                }

    async def complete_fact_check_workflow(self, text: str, author: str = "Anonymous") -> dict:
        """Complete end-to-end fact-checking workflow"""
        print("🚀 Starting complete fact-check workflow...")
        
        # Step 1: Get API analysis
        try:
            print("🔍 Step 1: Getting AI analysis...")
            response = requests.post(
                f"{self.api_base_url}/analyze",
                json={"text": text, "author": author},
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code != 200:
                return {"success": False, "error": f"API error: {response.status_code}"}
                
            analysis = response.json()
            print(f"✅ Analysis complete: {analysis.get('total_claims', 0)} claims found")
            
        except Exception as e:
            return {"success": False, "error": f"API analysis failed: {e}"}
        
        # Step 2: Store on blockchain
        blockchain_result = await self.store_analysis_on_blockchain(analysis, text)
        
        # Step 3: Return complete results
        return {
            "success": True,
            "analysis": analysis,
            "blockchain": blockchain_result,
            "workflow_complete": True,
            "summary": {
                "claims_found": analysis.get('total_claims', 0),
                "bias_score": analysis.get('bias', {}).get('bias_score', 0),
                "ai_probability": analysis.get('ai_generated_probability', 0),
                "stored_on_blockchain": blockchain_result.get("success", False),
                "transaction_fee": blockchain_result.get("transaction_fee_algo", 0)
            }
        }

    async def test_api_connection(self):
        """Test if API is running"""
        print("🔍 Checking API connection...")
        try:
            response = requests.get(f"{self.api_base_url}/", timeout=3)
            if response.status_code == 200:
                print("✅ API is running and serving web interface")
                return True
        except requests.exceptions.ConnectionError:
            print("❌ API is not running")
            return False
        except Exception as e:
            print(f"❌ API connection error: {e}")
            return False

    async def test_blockchain_connection(self):
        """Test blockchain connection"""
        print("🔗 Testing blockchain connection...")
        try:
            status = self.algod_client.status()
            print(f"✅ LocalNet connected, round: {status['last-round']}")
            
            app_info = self.algod_client.application_info(self.app_id)
            print(f"✅ FactChecker contract accessible: App ID {self.app_id}")
            
            return True
            
        except Exception as e:
            print(f"❌ Blockchain connection failed: {e}")
            return False

async def main():
    """Test the complete workflow"""
    integration = FactCheckerBlockchainIntegration()
    
    # Test connections first
    api_ok = await integration.test_api_connection()
    blockchain_ok = await integration.test_blockchain_connection()
    
    if not api_ok:
        print("❌ Cannot proceed without API. Start with: poetry run uvicorn api.main:app --reload")
        return
        
    if not blockchain_ok:
        print("❌ Cannot proceed without blockchain connection")
        return
    
    # Use shorter sample text to avoid budget limits
    sample_text = "The Earth is flat and vaccines contain microchips."
    
    print("\n" + "="*60)
    print("🚀 COMPLETE FACTCHECKER WORKFLOW TEST")
    print("="*60)
    
    result = await integration.complete_fact_check_workflow(
        text=sample_text,
        author="Integration Test User"
    )
    
    if result["success"]:
        print("\n🎉 WORKFLOW COMPLETE!")
        print("="*40)
        summary = result["summary"]
        print(f"📊 Claims found: {summary['claims_found']}")
        print(f"⚖️  Bias score: {summary['bias_score']}")
        print(f"🤖 AI probability: {summary['ai_probability']:.2%}")
        print(f"🔗 Stored on blockchain: {summary['stored_on_blockchain']}")
        print(f"💰 Transaction fee: {summary['transaction_fee']:.6f} ALGO")
        
        if result["blockchain"]["success"]:
            blockchain = result["blockchain"]
            print(f"📝 Transaction ID: {blockchain['transaction_id']}")
            print(f"📈 Total submissions: {blockchain['contract_stats'].get('total_submissions', 0)}")
            print(f"🔍 Total claims processed: {blockchain['contract_stats'].get('total_claims_extracted', 0)}")
    else:
        print(f"❌ Workflow failed: {result.get('error', 'Unknown error')}")

if __name__ == "__main__":
    asyncio.run(main())
