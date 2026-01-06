"""Setup file for the Degen Sniper bot."""
from setuptools import setup, find_packages

setup(
    name="degen-sniper",
    version="1.0.0",
    description="Automated crypto token sniper bot for Solana",
    packages=find_packages(),
    install_requires=[
        "aiohttp>=3.9.0",
        "websockets>=12.0",
        "solders>=0.18.0",
        "solana>=0.30.0",
        "base58>=2.1.1",
        "mnemonic>=0.20",
        "python-dotenv>=1.0.0",
    ],
    python_requires=">=3.11",
)

