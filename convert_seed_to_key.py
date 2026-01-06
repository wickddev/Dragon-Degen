#!/usr/bin/env python3
"""
⚠️ SECURITY WARNING: This script converts seed phrase to private key.
ONLY run this on your local computer. DELETE after use.
NEVER share your seed phrase or private key publicly.
"""

from mnemonic import Mnemonic
from solders.keypair import Keypair

def convert_seed_to_private_key(seed_phrase: str) -> str:
    """
    Convert a 12-word seed phrase to Solana private key.
    
    Args:
        seed_phrase: 12-word mnemonic phrase (space-separated)
    
    Returns:
        Base58-encoded private key
    """
    mnemonic = Mnemonic("english")
    
    # Validate seed phrase
    if not mnemonic.check(seed_phrase):
        raise ValueError("Invalid seed phrase! Check your words.")
    
    # Convert to seed bytes
    seed_bytes = mnemonic.to_seed(seed_phrase)
    
    # Generate keypair from first 32 bytes
    keypair = Keypair.from_seed(seed_bytes[:32])
    
    # Get private key in Base58 format
    private_key = keypair.secret().to_base58()
    
    return private_key


if __name__ == "__main__":
    print("=" * 70)
    print("⚠️  SEED PHRASE TO PRIVATE KEY CONVERTER")
    print("=" * 70)
    print()
    print("SECURITY WARNING:")
    print("- Only run this on your LOCAL computer")
    print("- NEVER share your seed phrase or private key")
    print("- DELETE this script after use")
    print("- If you shared your seed phrase publicly, CREATE A NEW WALLET")
    print()
    print("=" * 70)
    print()
    
    # Get seed phrase from user input (not hardcoded for security)
    seed_phrase = input("Enter your 12-word seed phrase: ").strip()
    
    if not seed_phrase:
        print("❌ No seed phrase provided!")
        exit(1)
    
    try:
        private_key = convert_seed_to_private_key(seed_phrase)
        
        print()
        print("=" * 70)
        print("✅ CONVERSION SUCCESSFUL")
        print("=" * 70)
        print()
        print("Your Private Key (Base58):")
        print("-" * 70)
        print(private_key)
        print("-" * 70)
        print()
        print("📝 Next steps:")
        print("1. Copy the private key above")
        print("2. Paste it into your .env file as: PRIVATE_KEY=...")
        print("3. DELETE this script file")
        print("4. If you shared your seed phrase publicly, CREATE A NEW WALLET")
        print()
        print("=" * 70)
        
    except ValueError as e:
        print(f"❌ Error: {e}")
        exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        exit(1)

