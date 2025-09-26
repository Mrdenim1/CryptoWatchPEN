"""
Web scraper for P2P market data
"""

import requests
import json
import random
import time
from typing import List, Dict, Optional
from datetime import datetime
import pandas as pd
from config import P2P_PLATFORMS, CRYPTO_CURRENCIES, FIAT_CURRENCY, REQUEST_TIMEOUT, MAX_RETRIES, USER_AGENTS


class P2PScraper:
    def __init__(self):
        self.session = requests.Session()
        
    def get_random_headers(self) -> Dict[str, str]:
        """Generate random headers to avoid detection"""
        return {
            'User-Agent': random.choice(USER_AGENTS),
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache'
        }
    
    def scrape_binance_p2p(self, crypto: str, trade_type: str = 'BUY') -> List[Dict]:
        """
        Scrape Binance P2P data
        trade_type: 'BUY' or 'SELL'
        """
        offers = []
        
        try:
            url = P2P_PLATFORMS['binance']['api_url']
            
            payload = {
                "proMerchant": None,
                "page": 1,
                "rows": 20,
                "payTypes": [],
                "countries": [],
                "publisherType": None,
                "tradeType": trade_type,
                "asset": crypto,
                "fiat": FIAT_CURRENCY,
                "merchantCheck": True
            }
            
            headers = self.get_random_headers()
            headers.update({
                'Content-Type': 'application/json',
                'Origin': 'https://p2p.binance.com',
                'Referer': 'https://p2p.binance.com/en/trade/all-payments/USDT'
            })
            
            for attempt in range(MAX_RETRIES):
                try:
                    response = self.session.post(url, json=payload, headers=headers, timeout=REQUEST_TIMEOUT)
                    response.raise_for_status()
                    
                    data = response.json()
                    
                    if data.get('success') and data.get('data'):
                        for item in data['data']:
                            adv = item.get('adv', {})
                            advertiser = item.get('advertiser', {})
                            
                            offer = {
                                'platform': 'Binance P2P',
                                'crypto': crypto,
                                'fiat': FIAT_CURRENCY,
                                'trade_type': trade_type,
                                'price': float(adv.get('price', 0)),
                                'available_amount': float(adv.get('surplusAmount', 0)),
                                'min_limit': float(adv.get('minSingleTransAmount', 0)),
                                'max_limit': float(adv.get('maxSingleTransAmount', 0)),
                                'payment_methods': [method.get('identifier', '') for method in adv.get('tradeMethods', [])],
                                'merchant_name': advertiser.get('nickName', ''),
                                'completion_rate': float(advertiser.get('monthFinishRate', 0)) * 100,
                                'orders_completed': advertiser.get('monthOrderCount', 0),
                                'link': f"https://p2p.binance.com/en/advertiserDetail?advertiserNo={advertiser.get('userNo', '')}",
                                'timestamp': datetime.now()
                            }
                            offers.append(offer)
                    
                    break  # Success, exit retry loop
                    
                except requests.exceptions.RequestException as e:
                    if attempt == MAX_RETRIES - 1:
                        print(f"Failed to scrape Binance P2P after {MAX_RETRIES} attempts: {e}")
                    else:
                        time.sleep(2 ** attempt)  # Exponential backoff
                        
        except Exception as e:
            print(f"Error scraping Binance P2P {crypto} {trade_type}: {e}")
            
        return offers
    
    def scrape_all_offers(self) -> List[Dict]:
        """Scrape offers from all enabled platforms"""
        all_offers = []
        
        # Only scrape from enabled platforms
        if P2P_PLATFORMS['binance']['enabled']:
            for crypto in CRYPTO_CURRENCIES:
                # Get buy offers (people buying crypto, selling fiat)
                buy_offers = self.scrape_binance_p2p(crypto, 'BUY')
                all_offers.extend(buy_offers)
                
                # Small delay between requests
                time.sleep(1)
                
                # Get sell offers (people selling crypto, buying fiat)
                sell_offers = self.scrape_binance_p2p(crypto, 'SELL')
                all_offers.extend(sell_offers)
                
                # Small delay between different cryptos
                time.sleep(1)
        
        return all_offers
    
    def get_market_data(self) -> pd.DataFrame:
        """Get current market data and return as DataFrame"""
        offers = self.scrape_all_offers()
        
        if offers:
            df = pd.DataFrame(offers)
            return df
        else:
            # Return empty DataFrame with expected columns
            columns = [
                'platform', 'crypto', 'fiat', 'trade_type', 'price', 
                'available_amount', 'min_limit', 'max_limit', 'payment_methods',
                'merchant_name', 'completion_rate', 'orders_completed', 'link', 'timestamp'
            ]
            return pd.DataFrame(data=None, columns=columns)


if __name__ == "__main__":
    scraper = P2PScraper()
    data = scraper.get_market_data()
    print(f"Scraped {len(data)} offers")
    if not data.empty:
        print(data.head())
