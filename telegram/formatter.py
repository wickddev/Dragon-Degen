"""Message formatting utilities for Telegram."""
from typing import List, Dict, Any
from datetime import datetime

from core.utils import format_sol, format_percent, truncate_address


def format_status(
    state: str,
    total_pnl: float,
    today_trades: int,
    open_positions: int,
    daily_limit: int
) -> str:
    """Format bot status message."""
    pnl_sign = "📈" if total_pnl >= 0 else "📉"
    pnl_str = format_sol(total_pnl)
    
    return f"""
🤖 *Bot Status*

*State:* {state.upper()}
*Total P&L:* {pnl_sign} {pnl_str}
*Today's Trades:* {today_trades}/{daily_limit}
*Open Positions:* {open_positions}

{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
""".strip()


def format_positions(positions: List[Dict[str, Any]], current_prices: Dict[str, float] = None) -> str:
    """Format open positions message."""
    if not positions:
        return "📭 *No open positions*"
    
    current_prices = current_prices or {}
    lines = ["📊 *Open Positions*\n"]
    
    for pos in positions:
        token_addr = truncate_address(pos["token_address"])
        symbol = pos.get("token_symbol", "N/A")
        entry_price = pos["entry_price"]
        entry_sol = pos["entry_amount_sol"]
        
        # Calculate unrealized PnL if current price available
        if pos["token_address"] in current_prices:
            current_price = current_prices[pos["token_address"]]
            tokens = pos["entry_amount_tokens"]
            current_value = tokens * current_price
            unrealized_pnl = current_value - entry_sol
            unrealized_pnl_pct = (unrealized_pnl / entry_sol) * 100 if entry_sol > 0 else 0
            pnl_emoji = "🟢" if unrealized_pnl >= 0 else "🔴"
            pnl_str = f"{pnl_emoji} {format_sol(unrealized_pnl)} ({format_percent(unrealized_pnl_pct)})"
        else:
            pnl_str = "⏳ Price unavailable"
        
        lines.append(
            f"• *{symbol}* (`{token_addr}`)\n"
            f"  Entry: {format_sol(entry_sol)} @ {entry_price:.8f}\n"
            f"  {pnl_str}\n"
        )
    
    return "\n".join(lines)


def format_trade_notification(
    action: str,
    token_symbol: str,
    token_address: str,
    amount_sol: float,
    tx_hash: str = None,
    profit_loss: float = None
) -> str:
    """Format trade execution notification."""
    action_emoji = "🟢" if action.upper() == "BUY" else "🔴"
    action_text = action.upper()
    
    lines = [
        f"{action_emoji} *{action_text}*",
        f"Token: *{token_symbol}*",
        f"Address: `{truncate_address(token_address)}`",
        f"Amount: {format_sol(amount_sol)}"
    ]
    
    if tx_hash:
        lines.append(f"TX: `{truncate_address(tx_hash, 8, 8)}`")
    
    if profit_loss is not None:
        pnl_emoji = "💰" if profit_loss > 0 else "💸"
        pnl_str = format_sol(profit_loss)
        lines.append(f"{pnl_emoji} P&L: {pnl_str}")
    
    return "\n".join(lines)


def format_error_message(error: str) -> str:
    """Format error message."""
    return f"❌ *Error*\n\n{error}"


def format_success_message(message: str) -> str:
    """Format success message."""
    return f"✅ {message}"


def format_stats(
    state: str,
    total_pnl: float,
    today_trades: int,
    open_positions: int,
    daily_limit: int,
    balance: float,
    total_closed: int,
    wins: int,
    losses: int,
    win_rate: float,
    avg_pnl: float
) -> str:
    """Format detailed statistics message."""
    pnl_sign = "📈" if total_pnl >= 0 else "📉"
    pnl_str = format_sol(total_pnl)
    avg_pnl_str = format_sol(avg_pnl)
    
    return f"""
📊 *Detailed Statistics*

*Bot State:* {state.upper()}
*Wallet Balance:* {format_sol(balance)}

*Performance:*
• Total P&L: {pnl_sign} {pnl_str}
• Average P&L: {format_sol(avg_pnl)}
• Win Rate: {win_rate:.1f}% ({wins}W / {losses}L)
• Total Closed Trades: {total_closed}

*Today:*
• Trades: {today_trades}/{daily_limit}
• Open Positions: {open_positions}

{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
""".strip()

