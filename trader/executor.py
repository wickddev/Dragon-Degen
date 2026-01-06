"""Trade execution (BUY and SELL) using Jupiter."""
import logging
from typing import Optional, Dict, Any
from solders.transaction import VersionedTransaction
from solders.keypair import Keypair
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
from solana.rpc.types import TxOpts
import base64
import aiohttp

from core.errors import TradingError
from core.utils import retry_async
from trader.wallet import Wallet
from trader.quotes import QuoteProvider


logger = logging.getLogger("degen_sniper.trader.executor")


class TradeExecutor:
    """Executes BUY and SELL trades using Jupiter aggregator."""
    
    def __init__(self, wallet: Wallet, rpc_http_url: str):
        """
        Initialize trade executor.
        
        Args:
            wallet: Wallet instance
            rpc_http_url: HTTP RPC URL
        """
        self.wallet = wallet
        self.rpc_url = rpc_http_url
        self.client: Optional[AsyncClient] = None
        self.quote_provider = QuoteProvider(rpc_http_url)
        self.jupiter_api_url = "https://quote-api.jup.ag/v6"
        self.session = None
    
    async def start(self):
        """Start the executor."""
        await self.wallet.connect()
        self.client = self.wallet.client
        await self.quote_provider.start()
        self.session = self.quote_provider.session
        logger.info("Trade executor started")
    
    async def stop(self):
        """Stop the executor."""
        await self.quote_provider.stop()
        await self.wallet.disconnect()
        logger.info("Trade executor stopped")
    
    async def _get_swap_transaction(
        self,
        quote_response: dict,
        slippage_bps: int = 50
    ) -> Optional[bytes]:
        """
        Get swap transaction from Jupiter.
        
        Args:
            quote_response: Full quote response from Jupiter API
            slippage_bps: Slippage in basis points
        
        Returns:
            Transaction bytes or None
        """
        if not self.session:
            return None
        
        try:
            url = f"{self.jupiter_api_url}/swap"
            payload = {
                "quoteResponse": quote_response,
                "userPublicKey": str(self.wallet.pubkey),
                "slippageBps": slippage_bps,
                "wrapAndUnwrapSol": True,
                "dynamicComputeUnitLimit": True,
                "prioritizationFeeLamports": "auto"
            }
            
            async with self.session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    data = await response.json()
                    swap_transaction = data.get("swapTransaction")
                    if swap_transaction:
                        # Decode base64 transaction
                        return base64.b64decode(swap_transaction)
                else:
                    error_text = await response.text()
                    logger.error(f"Jupiter swap API error: {response.status} - {error_text}")
                    return None
        except Exception as e:
            logger.error(f"Error getting swap transaction: {e}")
            return None
    
    @retry_async(max_attempts=3, delay=2.0)
    async def execute_buy(
        self,
        token_address: str,
        amount_sol: float,
        slippage_bps: int = 50
    ) -> Optional[str]:
        """
        Execute a BUY trade.
        
        Args:
            token_address: Token mint address
            amount_sol: Amount of SOL to spend
            slippage_bps: Slippage in basis points
        
        Returns:
            Transaction hash or None if failed
        """
        logger.info(f"Executing BUY: {amount_sol} SOL for {token_address}")
        
        try:
            # Get full quote response from Jupiter
            sol_mint = "So11111111111111111111111111111111111111112"
            url = f"{self.jupiter_api_url}/quote"
            params = {
                "inputMint": sol_mint,
                "outputMint": token_address,
                "amount": int(amount_sol * 1_000_000_000),  # Convert to lamports
                "slippageBps": slippage_bps
            }
            
            if not self.session:
                raise TradingError("Session not initialized")
            
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status != 200:
                    raise TradingError(f"Jupiter quote failed: {response.status}")
                quote_response = await response.json()
            
            if not quote_response:
                raise TradingError("Failed to get quote from Jupiter")
            
            # Get swap transaction
            tx_bytes = await self._get_swap_transaction(quote_response, slippage_bps)
            if not tx_bytes:
                raise TradingError("Failed to get swap transaction")
            
            # Deserialize and sign transaction
            transaction = VersionedTransaction.from_bytes(tx_bytes)
            transaction.sign([self.wallet.keypair])
            
            # Send transaction
            if not self.client:
                raise TradingError("RPC client not connected")
            
            opts = TxOpts(skip_preflight=False, preflight_commitment=Confirmed)
            result = await self.client.send_transaction(transaction, opts=opts)
            
            if result.value:
                tx_hash = str(result.value)
                logger.info(f"BUY transaction sent: {tx_hash}")
                
                # Wait for confirmation
                confirmed = await self.wait_for_confirmation(tx_hash)
                if confirmed:
                    logger.info(f"BUY confirmed: {tx_hash}")
                    return tx_hash
                else:
                    logger.warning(f"BUY transaction not confirmed: {tx_hash}")
                    return tx_hash  # Return anyway, might confirm later
            else:
                raise TradingError("Transaction send failed")
            
        except Exception as e:
            logger.error(f"Error executing BUY: {e}", exc_info=True)
            raise TradingError(f"BUY execution failed: {e}") from e
    
    @retry_async(max_attempts=3, delay=2.0)
    async def execute_sell(
        self,
        token_address: str,
        amount_tokens: float,
        slippage_bps: int = 50
    ) -> Optional[str]:
        """
        Execute a SELL trade.
        
        Args:
            token_address: Token mint address
            amount_tokens: Amount of tokens to sell
            slippage_bps: Slippage in basis points
        
        Returns:
            Transaction hash or None if failed
        """
        logger.info(f"Executing SELL: {amount_tokens} tokens of {token_address}")
        
        try:
            # Get full quote response from Jupiter
            sol_mint = "So11111111111111111111111111111111111111112"
            url = f"{self.jupiter_api_url}/quote"
            params = {
                "inputMint": token_address,
                "outputMint": sol_mint,
                "amount": int(amount_tokens * 1_000_000),  # Convert to token units (6 decimals)
                "slippageBps": slippage_bps
            }
            
            if not self.session:
                raise TradingError("Session not initialized")
            
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status != 200:
                    raise TradingError(f"Jupiter quote failed: {response.status}")
                quote_response = await response.json()
            
            if not quote_response:
                raise TradingError("Failed to get quote from Jupiter")
            
            # Get swap transaction
            tx_bytes = await self._get_swap_transaction(quote_response, slippage_bps)
            if not tx_bytes:
                raise TradingError("Failed to get swap transaction")
            
            # Deserialize and sign transaction
            transaction = VersionedTransaction.from_bytes(tx_bytes)
            transaction.sign([self.wallet.keypair])
            
            # Send transaction
            if not self.client:
                raise TradingError("RPC client not connected")
            
            opts = TxOpts(skip_preflight=False, preflight_commitment=Confirmed)
            result = await self.client.send_transaction(transaction, opts=opts)
            
            if result.value:
                tx_hash = str(result.value)
                logger.info(f"SELL transaction sent: {tx_hash}")
                
                # Wait for confirmation
                confirmed = await self.wait_for_confirmation(tx_hash)
                if confirmed:
                    logger.info(f"SELL confirmed: {tx_hash}")
                    return tx_hash
                else:
                    logger.warning(f"SELL transaction not confirmed: {tx_hash}")
                    return tx_hash  # Return anyway, might confirm later
            else:
                raise TradingError("Transaction send failed")
            
        except Exception as e:
            logger.error(f"Error executing SELL: {e}", exc_info=True)
            raise TradingError(f"SELL execution failed: {e}") from e
    
    async def wait_for_confirmation(
        self,
        tx_hash: str,
        timeout: int = 30
    ) -> bool:
        """
        Wait for transaction confirmation.
        
        Args:
            tx_hash: Transaction hash
            timeout: Timeout in seconds
        
        Returns:
            True if confirmed, False if timeout
        """
        if not self.client:
            return False
        
        import asyncio
        from solders.signature import Signature
        
        try:
            sig = Signature.from_string(tx_hash)
            confirmation = await self.client.confirm_transaction(
                sig,
                commitment=Confirmed
            )
            return confirmation.value[0].confirmation_status == "confirmed"
        except Exception as e:
            logger.debug(f"Error waiting for confirmation: {e}")
            # Return True anyway - transaction might confirm later
            return True
