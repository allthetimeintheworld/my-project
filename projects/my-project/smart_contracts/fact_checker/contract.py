from algopy import ARC4Contract, String, UInt64, GlobalState, Bytes, op, BoxRef
from algopy.arc4 import abimethod


class FactChecker(ARC4Contract):
    def __init__(self) -> None:
        super().__init__()
        self.total_submissions = GlobalState(UInt64(0))
        self.total_claims_extracted = GlobalState(UInt64(0))
        self.total_analyses_stored = GlobalState(UInt64(0))

    @abimethod()
    def store_complete_analysis(
        self,
        text: String,
        author: String,
        total_claims: UInt64,
        bias_score: UInt64,      # Pass as 0-10000 (percentage * 100)
        bias_indicators: UInt64,
        sentiment_polarity: UInt64,  # Pass as 0-20000 (polarity + 1) * 10000
        ai_probability: UInt64,     # Pass as 0-10000 (percentage * 100)
        processing_time: UInt64
    ) -> UInt64:
        """Store complete analysis results on blockchain"""
        
        # Generate unique analysis ID
        self.total_analyses_stored.value += 1
        analysis_id = self.total_analyses_stored.value
        
        # Create text hash for verification
        text_hash = op.sha256(text.bytes)
        
        # Store main analysis data in box storage
        # Format: hash(32) + author_len(8) + author + stats(48)
        analysis_data = op.concat(
            text_hash,                           # 32 bytes
            op.itob(len(author.bytes)),         # 8 bytes - author length
            author.bytes,                       # variable bytes - author
            op.itob(total_claims),              # 8 bytes
            op.itob(bias_score),                # 8 bytes  
            op.itob(bias_indicators),           # 8 bytes
            op.itob(sentiment_polarity),        # 8 bytes
            op.itob(ai_probability),            # 8 bytes
            op.itob(processing_time),           # 8 bytes
            op.itob(op.Global.latest_timestamp) # 8 bytes
        )
        
        # Store in box storage using analysis_id as key
        box_key = op.itob(analysis_id)
        box = BoxRef(key=box_key)
        box.value = analysis_data
        
        return analysis_id

    @abimethod()
    def store_claim_details(
        self,
        analysis_id: UInt64,
        claim_index: UInt64,
        claim_text: String,
        veracity_score: UInt64,  # Pass as 0-10000 (percentage * 100)
        source_count: UInt64
    ) -> String:
        """Store individual claim data for an analysis"""
        
        # Format: claim_len(8) + claim_text + veracity(8) + sources(8)
        claim_data = op.concat(
            op.itob(len(claim_text.bytes)),  # 8 bytes - claim length
            claim_text.bytes,               # variable bytes - claim text
            op.itob(veracity_score),        # 8 bytes
            op.itob(source_count)           # 8 bytes
        )
        
        # Store in box with composite key: analysis_id + claim_index
        box_key = op.concat(op.itob(analysis_id), op.itob(claim_index))
        box = BoxRef(key=box_key)
        box.value = claim_data
        
        return String("Claim stored successfully")

    @abimethod()
    def get_analysis_summary(self, analysis_id: UInt64) -> String:
        """Get basic analysis summary"""
        box_key = op.itob(analysis_id)
        box = BoxRef(key=box_key)
        
        if box.maybe():
            data = box.value
            # Extract basic stats from stored data
            bias_score = op.btoi(op.extract(data, 48, 8))  # Skip hash(32) + author_len(8) + author + claims(8)
            ai_prob = op.btoi(op.extract(data, 72, 8))     # Skip to ai_probability position
            
            return String("Analysis found - stored on blockchain")
        else:
            return String("Analysis not found")

    @abimethod()
    def verify_text_integrity(self, analysis_id: UInt64, original_text: String) -> String:
        """Verify if text matches stored hash"""
        box_key = op.itob(analysis_id)
        box = BoxRef(key=box_key)
        
        if box.maybe():
            stored_data = box.value
            stored_hash = op.extract(stored_data, 0, 32)  # First 32 bytes are the hash
            current_hash = op.sha256(original_text.bytes)
            
            if stored_hash == current_hash:
                return String("Text integrity verified")
            else:
                return String("Text integrity check FAILED")
        else:
            return String("Analysis not found")

    @abimethod()
    def get_claim_summary(self, analysis_id: UInt64, claim_index: UInt64) -> String:
        """Get basic claim summary"""
        box_key = op.concat(op.itob(analysis_id), op.itob(claim_index))
        box = BoxRef(key=box_key)
        
        if box.maybe():
            return String("Claim found - stored on blockchain")
        else:
            return String("Claim not found")

    @abimethod()
    def get_text_hash(self, text: String) -> Bytes:
        """Generate SHA256 hash for text verification"""
        return op.sha256(text.bytes)

    @abimethod()
    def get_total_submissions(self) -> UInt64:
        """Get total number of text submissions"""
        return self.total_submissions.value

    @abimethod()
    def get_total_claims(self) -> UInt64:
        """Get total claims extracted across all submissions"""
        return self.total_claims_extracted.value

    @abimethod()
    def get_total_analyses_stored(self) -> UInt64:
        """Get total number of complete analyses stored"""
        return self.total_analyses_stored.value

    @abimethod()
    def submit_text_for_analysis(self, text: String) -> UInt64:
        """Submit text and get submission ID"""
        self.total_submissions.value += 1
        return self.total_submissions.value

    @abimethod()
    def extract_claims_count(self, text: String) -> UInt64:
        """Count potential claims by counting sentences"""
        text_bytes = text.bytes
        period_count = UInt64(0)
        
        # Simple loop with fixed limit for demo
        i = UInt64(0)
        while i < UInt64(100):  # Process first 100 bytes max
            if i < len(text_bytes):
                current_byte = op.getbyte(text_bytes, i)
                if current_byte == 46:  # ASCII for '.'
                    period_count += 1
            i += 1
        
        # Update global counter
        self.total_claims_extracted.value += period_count
        return period_count

    @abimethod()
    def reset_all_stats(self) -> String:
        """Reset all counters for testing"""
        self.total_submissions.value = UInt64(0)
        self.total_claims_extracted.value = UInt64(0)
        self.total_analyses_stored.value = UInt64(0)
        return String("All stats reset successfully")

    @abimethod()
    def get_contract_info(self) -> String:
        """Get contract information"""
        return String("FactChecker v2.0 - Complete Analysis Storage")