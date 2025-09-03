#!/usr/bin/env python3
"""
Blockchain Data Query Tool for FactChecker Contract
This script shows how to check stored analysis data on the blockchain
"""

import asyncio
from algosdk.v2client import algod
from algosdk import account, mnemonic
from smart_contracts.artifacts.fact_checker.fact_checker_client import FactCheckerClient
import json


class BlockchainDataReader:
    def __init__(self, algod_client, app_id):
        self.algod_client = algod_client
        self.app_id = app_id
        self.client = FactCheckerClient(
            algod_client=algod_client,
            app_id=app_id
        )

    async def get_contract_stats(self):
        """Get basic contract statistics"""
        print("📊 Contract Statistics:")
        print("-" * 40)
        
        try:
            total_submissions = await self.client.get_total_submissions()
            total_analyses = await self.client.get_total_analyses_stored()
            total_claims = await self.client.get_total_claims()
            contract_info = await self.client.get_contract_info()
            
            print(f"Contract Info: {contract_info.return_value}")
            print(f"Total Submissions: {total_submissions.return_value}")
            print(f"Total Analyses Stored: {total_analyses.return_value}")
            print(f"Total Claims Extracted: {total_claims.return_value}")
            
        except Exception as e:
            print(f"Error getting stats: {e}")

    async def get_analysis_data(self, analysis_id):
        """Retrieve complete analysis data by ID"""
        print(f"\n🔍 Analysis ID {analysis_id} Details:")
        print("-" * 50)
        
        try:
            # Get main analysis data
            analysis_result = await self.client.get_analysis_by_id(analysis_id)
            analysis = analysis_result.return_value
            
            print(f"Author: {analysis.author}")
            print(f"Total Claims: {analysis.total_claims}")
            print(f"Bias Score: {analysis.bias_score / 100:.2f}%")
            print(f"Bias Indicators Found: {analysis.bias_indicators}")
            print(f"Sentiment Polarity: {(analysis.sentiment_polarity - 10000) / 100:.2f}")
            print(f"AI Generated Probability: {analysis.ai_probability / 100:.2f}%")
            print(f"Processing Time: {analysis.processing_time}ms")
            print(f"Timestamp: {analysis.timestamp}")
            print(f"Text Hash: {analysis.text_hash.hex()}")
            
            return analysis
            
        except Exception as e:
            print(f"Error retrieving analysis {analysis_id}: {e}")
            return None

    async def get_claim_data(self, analysis_id, claim_index):
        """Retrieve specific claim data"""
        print(f"\n📋 Claim {claim_index} for Analysis {analysis_id}:")
        print("-" * 40)
        
        try:
            claim_result = await self.client.get_claim_by_analysis_and_index(
                analysis_id, claim_index
            )
            claim = claim_result.return_value
            
            print(f"Claim Text: {claim.claim_text}")
            print(f"Veracity Score: {claim.veracity_score / 100:.2f}%")
            print(f"Sources Found: {claim.source_count}")
            
            return claim
            
        except Exception as e:
            print(f"Error retrieving claim {claim_index}: {e}")
            return None

    async def verify_text_integrity(self, analysis_id, original_text):
        """Verify if text matches stored hash"""
        print(f"\n🔐 Verifying Text Integrity for Analysis {analysis_id}:")
        print("-" * 50)
        
        try:
            verification_result = await self.client.verify_text_integrity(
                analysis_id, original_text
            )
            print(f"Result: {verification_result.return_value}")
            
        except Exception as e:
            print(f"Error verifying text: {e}")

    async def get_all_analyses(self, max_count=10):
        """Get data for multiple analyses"""
        print(f"\n📚 Recent Analyses (up to {max_count}):")
        print("=" * 60)
        
        try:
            total_analyses = await self.client.get_total_analyses_stored()
            total = total_analyses.return_value
            
            start_id = max(1, total - max_count + 1)
            
            for analysis_id in range(start_id, total + 1):
                await self.get_analysis_data(analysis_id)
                
        except Exception as e:
            print(f"Error getting all analyses: {e}")


async def main():
    """Main function to demonstrate blockchain data querying"""
    
    # Algorand testnet configuration
    algod_address = "https://testnet-api.algonode.cloud"
    algod_token = ""
    
    # Initialize Algorand client
    algod_client = algod.AlgodClient(algod_token, algod_address)
    
    # Replace with your deployed contract app ID
    app_id = 1234567890  # You'll get this when you deploy
    
    # Initialize blockchain data reader
    reader = BlockchainDataReader(algod_client, app_id)
    
    print("🚀 FactChecker Blockchain Data Query Tool")
    print("=" * 60)
    
    # Get contract statistics
    await reader.get_contract_stats()
    
    # Example: Get specific analysis data
    # await reader.get_analysis_data(1)
    
    # Example: Get specific claim data
    # await reader.get_claim_data(1, 0)
    
    # Example: Verify text integrity
    # await reader.verify_text_integrity(1, "Original text that was analyzed")
    
    # Get all recent analyses
    await reader.get_all_analyses(5)


def interactive_query():
    """Interactive mode for querying blockchain data"""
    print("\n🎯 Interactive Query Mode")
    print("Commands:")
    print("  stats - Get contract statistics")
    print("  analysis <id> - Get analysis by ID")
    print("  claim <analysis_id> <claim_index> - Get specific claim")
    print("  verify <analysis_id> <text> - Verify text integrity")
    print("  all - Get all recent analyses")
    print("  quit - Exit")
    
    while True:
        command = input("\nEnter command: ").strip().split()
        if not command:
            continue
            
        if command[0] == "quit":
            break
        elif command[0] == "stats":
            asyncio.run(reader.get_contract_stats())
        elif command[0] == "analysis" and len(command) > 1:
            try:
                analysis_id = int(command[1])
                asyncio.run(reader.get_analysis_data(analysis_id))
            except ValueError:
                print("Invalid analysis ID")
        elif command[0] == "claim" and len(command) > 2:
            try:
                analysis_id = int(command[1])
                claim_index = int(command[2])
                asyncio.run(reader.get_claim_data(analysis_id, claim_index))
            except ValueError:
                print("Invalid IDs")
        elif command[0] == "verify" and len(command) > 2:
            try:
                analysis_id = int(command[1])
                text = " ".join(command[2:])
                asyncio.run(reader.verify_text_integrity(analysis_id, text))
            except ValueError:
                print("Invalid analysis ID")
        elif command[0] == "all":
            asyncio.run(reader.get_all_analyses())
        else:
            print("Unknown command")


if __name__ == "__main__":
    print("Choose mode:")
    print("1. Run example queries")
    print("2. Interactive mode")
    
    choice = input("Enter choice (1 or 2): ").strip()
    
    if choice == "1":
        asyncio.run(main())
    elif choice == "2":
        # Note: You'll need to initialize the reader in interactive mode
        print("Interactive mode - modify script to set app_id first")
    else:
        print("Invalid choice")