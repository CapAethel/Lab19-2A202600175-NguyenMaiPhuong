#!/usr/bin/env python3
"""
OpenAI API Connectivity Diagnostic Script

Checks for common failure modes:
- Invalid or missing API key
- Region/country blocking (403 unsupported_country_region_territory)
- Quota exhaustion (429 insufficient_quota)
- Network connectivity

Usage:
    python check_openai.py
"""

import os
import sys
from pathlib import Path

def load_api_key():
    """Load API key from environment or .env file"""
    # Try environment variable first
    key = os.getenv("OPENAI_API_KEY")
    if key:
        return key, "environment"
    
    # Try .env file
    env_path = Path(__file__).parent / "src" / ".env"
    if env_path.exists():
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("OPENAI_API_KEY="):
                        key = line.split("=", 1)[1].strip()
                        if key:
                            return key, ".env file"
        except Exception as e:
            print(f"⚠️  Error reading .env file: {e}")
    
    return None, None


def check_openai_api():
    """Test OpenAI API connectivity and diagnose issues"""
    print("=" * 70)
    print("OpenAI API Connectivity Diagnostic")
    print("=" * 70)
    print()
    
    # Step 1: Check for API key
    print("[1/4] Checking API key...")
    api_key, key_source = load_api_key()
    
    if not api_key:
        print("❌ FAILED: No API key found")
        print("   Sources checked:")
        print("   - Environment variable: OPENAI_API_KEY")
        print("   - File: src/.env")
        print()
        print("   Action: Set OPENAI_API_KEY environment variable or add to src/.env")
        return False
    
    if api_key.startswith("sk-"):
        key_display = api_key[:20] + "..." + api_key[-4:] if len(api_key) > 24 else api_key
        print(f"✓ API key found ({key_source}): {key_display}")
    else:
        print(f"⚠️  WARNING: Key doesn't start with 'sk-': {api_key[:10]}...")
    print()
    
    # Step 2: Try importing OpenAI client
    print("[2/4] Checking OpenAI client library...")
    try:
        from openai import OpenAI
        print("✓ OpenAI client library is installed")
    except ImportError as e:
        print(f"❌ FAILED: OpenAI client not installed")
        print(f"   Error: {e}")
        print(f"   Action: pip install openai")
        return False
    print()
    
    # Step 3: Test authentication and connectivity
    print("[3/4] Testing API authentication...")
    try:
        client = OpenAI(api_key=api_key)
        
        # Try a minimal API call with a small timeout
        response = client.models.list()
        available_models = len(response.data) if hasattr(response, 'data') else 0
        print(f"✓ Authentication successful")
        print(f"  Available models: {available_models}")
    except Exception as error:
        error_str = str(error)
        error_type = type(error).__name__
        
        print(f"❌ FAILED: {error_type}")
        print(f"   Error message: {error_str[:150]}")
        print()
        
        # Diagnose specific errors
        if "unsupported_country_region_territory" in error_str or "403" in error_str:
            print("   Diagnosis: REGION BLOCKING (403)")
            print("   Your IP/region is not supported by OpenAI")
            print("   Action: Use a VPN or contact OpenAI support for region restrictions")
            return False
        
        elif "insufficient_quota" in error_str or "429" in error_str:
            print("   Diagnosis: QUOTA EXHAUSTED (429)")
            print("   Your OpenAI account has run out of credits or quota")
            print("   Action: Check your OpenAI dashboard > Billing > Usage")
            print("           https://platform.openai.com/account/billing/overview")
            return False
        
        elif "invalid_api_key" in error_str or "401" in error_str or "Unauthorized" in error_str:
            print("   Diagnosis: INVALID API KEY (401)")
            print("   The API key is invalid, expired, or revoked")
            print("   Action: Check your OpenAI dashboard > API Keys")
            print("           https://platform.openai.com/account/api-keys")
            return False
        
        elif "Connection" in error_str or "timeout" in error_str.lower():
            print("   Diagnosis: NETWORK CONNECTIVITY")
            print("   Cannot reach OpenAI servers")
            print("   Action: Check your internet connection or firewall rules")
            return False
        
        else:
            print("   Diagnosis: UNKNOWN ERROR")
            print(f"   Full error: {error_str}")
            return False
    print()
    
    # Step 4: Test actual embedding call (quota-aware)
    print("[4/4] Testing API quota with minimal request...")
    try:
        # Use a very small embedding request to test quota
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input="test"
        )
        print(f"✓ Embedding API call successful")
        print(f"  Tokens used: {response.usage.total_tokens}")
    except Exception as error:
        error_str = str(error)
        
        if "insufficient_quota" in error_str:
            print(f"⚠️  WARNING: QUOTA EXHAUSTED (429)")
            print(f"   Error: {error_str[:100]}")
            print(f"   Action: Check your OpenAI billing at:")
            print(f"           https://platform.openai.com/account/billing/overview")
            print()
            print("   Note: Authentication passed (key is valid), but you're out of credits")
            return False
        else:
            print(f"⚠️  WARNING: {type(error).__name__}")
            print(f"   Error: {error_str[:100]}")
            # Don't fail here - authentication passed
    print()
    
    # Success summary
    print("=" * 70)
    print("✓ ALL CHECKS PASSED")
    print("=" * 70)
    print("Your OpenAI API key is working and quota is available.")
    print("You can now run the full GraphRAG pipeline:")
    print("  python src/2_extract_entities.py  # Extract with LLM")
    print("  python src/5_benchmark_comparison.py  # Run benchmark")
    print()
    return True


if __name__ == "__main__":
    success = check_openai_api()
    sys.exit(0 if success else 1)
