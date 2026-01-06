"""Price quotes and market data."""
import logging
from typing import Optional
import aiohttp

from core.utils import retry_async


logger = logging.getLogger("degen_sniper.trader.quotes")


class QuoteProvider:
    """Provides price quotes for tokens."""
    
    def __init__(self, rpc_http_url: str):
        """
        Initialize quote provider.
        
        Args:
            rpc_http_url: HTTP RPC URL
        """
        self.rpc_url = rpc_http_url
        self.session: Optional[aiohttp.ClientSession] = None
        self.jupiter_api_url = "https://quote-api.jup.ag/v6"
    
    async def start(self):
        """Start the quote provider."""
        self.session = aiohttp.ClientSession()
    
    async def stop(self):
        """Stop the quote provider."""
        if self.session:
            await self.session.close()
    
    @retry_async(max_attempts=3, delay=1.0)
    async def get_price(self, token_address: str) -> Optional[float]:
        """
        Get current price for a token in SOL.
        
        Args:
            token_address: Token mint address
        
        Returns:
            Price in SOL or None if unavailable
        """
        if not self.session:
            return None
        
        try:
            # Use Jupiter API to get price
            # SOL mint: So11111111111111111111111111111111111111112
            sol_mint = "So11111111111111111111111111111111111111112"
            
            # Get quote for 1 token to SOL
            url = f"{self.jupiter_api_url}/quote"
            params = {
                "inputMint": token_address,
                "outputMint": sol_mint,
                "amount": 1000000,  # 1 token (assuming 6 decimals)
                "slippageBps": 50
            }
            
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("outAmount"):
                        # outAmount is in lamports, convert to SOL
                        out_amount_lamports = int(data["outAmount"])
                        price_sol = out_amount_lamports / 1_000_000_000
                        # Price per token (we requested 1 token)
                        return price_sol
                else:
                    logger.debug(f"Jupiter API returned status {response.status} for {token_address}")
                    return None
        except Exception as e:
            logger.debug(f"Error getting price for {token_address}: {e}")
            return None
    
    @retry_async(max_attempts=3, delay=1.0)
    async def get_quote(
        self,
        token_address: str,
        amount_sol: float,
        slippage_bps: int = 50,
        buy: bool = True
    ) -> Optional[dict]:
        """
        Get a quote for buying/selling tokens.
        
        Args:
            token_address: Token mint address
            amount_sol: Amount of SOL to spend (buy) or tokens to sell (sell)
            slippage_bps: Slippage in basis points
            buy: True for BUY, False for SELL
        
        Returns:
            Quote dictionary with expected tokens and price, or None
        """
        if not self.session:
            return None
        
        try:
            sol_mint = "So11111111111111111111111111111111111111112"
            
            url = f"{self.jupiter_api_url}/quote"
            
            if buy:
                # Buying tokens with SOL
                params = {
                    "inputMint": sol_mint,
                    "outputMint": token_address,
                    "amount": int(amount_sol * 1_000_000_000),  # Convert to lamports
                    "slippageBps": slippage_bps
                }
            else:
                # Selling tokens for SOL
                # For sell, amount is in token units (assuming 6 decimals)
                params = {
                    "inputMint": token_address,
                    "outputMint": sol_mint,
                    "amount": int(amount_sol * 1_000_000),  # Convert to token units
                    "slippageBps": slippage_bps
                }
            
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status == 200:
                    data = await response.json()
                    return {
                        "input_amount": data.get("inAmount"),
                        "output_amount": data.get("outAmount"),
                        "price_impact": data.get("priceImpactPct"),
                        "route": data.get("routePlan")
                    }
                else:
                    logger.warning(f"Jupiter quote failed: {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error getting quote: {e}")
            return None
