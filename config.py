"""
Configuration file for P2P market monitoring
"""

# Monitoring settings
MONITORING_INTERVAL = 20  # seconds
MAX_HISTORICAL_RECORDS = 1000

# P2P platforms configuration
P2P_PLATFORMS = {
    'binance': {
        'name': 'Binance P2P',
        'base_url': 'https://p2p.binance.com/en/trade',
        'api_url': 'https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search',
        'enabled': True
    },
    'kucoin': {
        'name': 'KuCoin P2P',
        'base_url': 'https://www.kucoin.com/p2p',
        'api_url': 'https://www.kucoin.com/api/otc/item/getAdvList',
        'enabled': False  # Can be enabled when API endpoints are confirmed
    }
}

# Currencies to monitor
CRYPTO_CURRENCIES = ['USDT', 'USDC']
FIAT_CURRENCY = 'PEN'

# Scraping settings
REQUEST_TIMEOUT = 10
MAX_RETRIES = 3
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
]
