"""Wallet management and balance tracking."""
import logging
from typing import Optional
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed

from core.errors import WalletError
from core.utils import retry_async


logger = logging.getLogger("degen_sniper.trader.wallet")


class Wallet:
    """Manages wallet operations and balance."""
    
    def __init__(self, private_key: str, rpc_http_url: str):
        """
        Initialize wallet.
        
        Args:
            private_key: Base58-encoded private key
            rpc_http_url: HTTP RPC URL for Solana
        """
        try:
            # Parse private key
            from base58 import b58decode
            key_bytes = b58decode(private_key)
            self.keypair = Keypair.from_bytes(key_bytes)
            self.pubkey = self.keypair.pubkey()
        except Exception as e:
            raise WalletError(f"Invalid private key: {e}") from e
        
        self.rpc_url = rpc_http_url
        self.client: Optional[AsyncClient] = None
        logger.info(f"Wallet initialized: {self.pubkey}")
    
    async def connect(self):
        """Connect to RPC."""
        self.client = AsyncClient(self.rpc_url, commitment=Confirmed)
        logger.debug("Wallet connected to RPC")
    
    async def disconnect(self):
        """Disconnect from RPC."""
        if self.client:
            await self.client.close()
            self.client = None
    
    @retry_async(max_attempts=3, delay=1.0)
    async def get_balance(self) -> float:
        """
        Get SOL balance.
        
        Returns:
            Balance in SOL
        """
        if not self.client:
            raise WalletError("Wallet not connected")
        
        try:
            response = await self.client.get_balance(self.pubkey)
            if response.value is None:
                raise WalletError("Failed to get balance")
            
            # Convert lamports to SOL
            lamports = response.value
            sol_balance = lamports / 1_000_000_000
            return sol_balance
        except Exception as e:
            raise WalletError(f"Error getting balance: {e}") from e
    
    def get_address(self) -> str:
        """Get wallet address as string."""
        return str(self.pubkey)
    
    def get_keypair(self) -> Keypair:
        """Get keypair (for signing transactions)."""
        return self.keypair

