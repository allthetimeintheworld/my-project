#!/usr/bin/env python3
"""
Complete FactChecker integration: API + Blockchain storage
"""

import asyncio
import requests
import json
from algosdk.v2client import algod
from algosdk import account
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

    async def test_api_connection(self):
        """Test if API is running"""
        print("🔍 Checking API connection...")
        try:
            # Test the root endpoint since we know it returns HTML
            response = requests.get(f"{self.api_base_url}/", timeout=3)
            if response.status_code == 200:
                print("✅ API is running and serving web interface")
                return True
        except requests.exceptions.ConnectionError:
            print("❌ API is not running - will test blockchain only")
            return False
        except Exception as e:
            print(f"❌ API connection error: {e}")
            return False

    async def test_blockchain_only(self):
        """Test just the blockchain connection"""
        print("🔗 Testing blockchain connection...")
        try:
            # Test LocalNet connection
            status = self.algod_client.status()
            print(f"✅ LocalNet connected, round: {status['last-round']}")
            
            # Test contract access
            app_info = self.algod_client.application_info(self.app_id)
            print(f"✅ FactChecker contract accessible: App ID {self.app_id}")
            
            # Show current state
            global_state = app_info['params'].get('global-state', [])
            for state in global_state:
                key = state['key']
                value = state['value']['uint'] if state['value']['type'] == 2 else state['value']['bytes']
                print(f"📊 {key}: {value}")
            
            return True
            
        except Exception as e:
            print(f"❌ Blockchain connection failed: {e}")
            return False

    async def test_full_workflow(self, text: str):
        """Test the complete workflow"""
        print("🚀 Testing complete FactChecker workflow...")
        
        # 1. Test API
        api_running = await self.test_api_connection()
        
        # 2. Test blockchain
        blockchain_ok = await self.test_blockchain_only()
        
        if not blockchain_ok:
            print("❌ Cannot proceed without blockchain connection")
            return
            
        if api_running:
            print("✅ Both API and blockchain are working!")
            
            # 3. Test the actual analysis endpoint
            try:
                print("🔍 Testing analysis endpoint...")
                response = requests.post(
                    f"{self.api_base_url}/analyze",
                    json={"text": text, "author": "Integration Test"},
                    headers={"Content-Type": "application/json"},
                    timeout=30
                )
                
                if response.status_code == 200:
                    try:
                        analysis = response.json()
                        print(f"✅ Analysis complete!")
                        print(f"📊 Response keys: {list(analysis.keys())}")
                        
                        # Display whatever data we get back
                        if 'claims' in analysis:
                            print(f"🔍 Claims found: {len(analysis.get('claims', []))}")
                        if 'bias' in analysis:
                            print(f"📊 Bias analysis: {analysis.get('bias')}")
                        if 'ai_generated_probability' in analysis:
                            print(f"🤖 AI probability: {analysis.get('ai_generated_probability')}")
                        
                        # TODO: Store results on blockchain
                        print("🔗 Ready to store results on blockchain!")
                        return analysis
                        
                    except ValueError as e:
                        print(f"❌ Failed to parse JSON response: {e}")
                        print(f"Raw response: {response.text[:500]}...")
                        
                else:
                    print(f"❌ API error: {response.status_code}")
                    print(f"Response: {response.text[:500]}...")
                    
            except Exception as e:
                print(f"❌ Analysis error: {e}")
        else:
            print("⚠️  Blockchain is ready, but API needs to be started")
            print("🎯 Start API with: poetry run uvicorn api.main:app --reload")

async def main():
    integration = FactCheckerBlockchainIntegration()
    
    sample_text = "The Earth is flat and vaccines contain microchips. Climate change is a hoax invented by scientists to get funding."
    await integration.test_full_workflow(sample_text)

if __name__ == "__main__":
    asyncio.run(main())