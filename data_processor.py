"""
Data processing functions for P2P market analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta


class P2PDataProcessor:
    def __init__(self):
        self.historical_data = []
        
    def add_data(self, df: pd.DataFrame):
        """Add new data to historical records"""
        if not df.empty:
            # Add timestamp if not present
            if 'scrape_timestamp' not in df.columns:
                df['scrape_timestamp'] = datetime.now()
            
            self.historical_data.append(df.copy())
            
            # Keep only last 100 records to avoid memory issues
            if len(self.historical_data) > 100:
                self.historical_data = self.historical_data[-100:]
    
    def calculate_spreads(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate spreads between buy and sell offers for each crypto"""
        if df.empty:
            return pd.DataFrame()
        
        spreads = []
        
        for crypto in df['crypto'].unique():
            crypto_data = df[df['crypto'] == crypto]
            
            # Get buy and sell offers
            buy_offers = crypto_data[crypto_data['trade_type'] == 'BUY']
            sell_offers = crypto_data[crypto_data['trade_type'] == 'SELL']
            
            if len(buy_offers) > 0 and len(sell_offers) > 0:
                # Get highest buy price (best price for sellers)
                max_buy_price = buy_offers['price'].max()
                max_buy_offer = buy_offers[buy_offers['price'] == max_buy_price].iloc[0]
                
                # Get lowest sell price (best price for buyers)
                min_sell_price = sell_offers['price'].min()
                min_sell_offer = sell_offers[sell_offers['price'] == min_sell_price].iloc[0]
                
                # Calculate spread
                spread_absolute = max_buy_price - min_sell_price
                spread_percentage = (spread_absolute / min_sell_price) * 100 if min_sell_price > 0 else 0
                
                spread_data = {
                    'crypto': crypto,
                    'buy_price': max_buy_price,
                    'sell_price': min_sell_price,
                    'spread_absolute': spread_absolute,
                    'spread_percentage': spread_percentage,
                    'buy_merchant': max_buy_offer['merchant_name'],
                    'sell_merchant': min_sell_offer['merchant_name'],
                    'buy_link': max_buy_offer['link'],
                    'sell_link': min_sell_offer['link'],
                    'buy_available': max_buy_offer['available_amount'],
                    'sell_available': min_sell_offer['available_amount'],
                    'buy_platform': max_buy_offer['platform'],
                    'sell_platform': min_sell_offer['platform'],
                    'timestamp': datetime.now()
                }
                
                spreads.append(spread_data)
        
        return pd.DataFrame(spreads)
    
    def get_top_spreads(self, df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
        """Get top spreads by percentage"""
        if df.empty:
            return pd.DataFrame()
        
        return df.nlargest(top_n, 'spread_percentage')
    
    def get_market_summary(self, df: pd.DataFrame) -> Dict:
        """Get market summary statistics"""
        if df.empty:
            return {
                'total_offers': 0,
                'unique_merchants': 0,
                'avg_completion_rate': 0,
                'price_ranges': {}
            }
        
        summary = {
            'total_offers': len(df),
            'unique_merchants': df['merchant_name'].nunique(),
            'avg_completion_rate': df['completion_rate'].mean(),
            'last_update': datetime.now(),
            'price_ranges': {}
        }
        
        # Price ranges by crypto and trade type
        for crypto in df['crypto'].unique():
            crypto_data = df[df['crypto'] == crypto]
            summary['price_ranges'][crypto] = {}
            
            for trade_type in crypto_data['trade_type'].unique():
                type_data = crypto_data[crypto_data['trade_type'] == trade_type]
                summary['price_ranges'][crypto][trade_type] = {
                    'min': type_data['price'].min(),
                    'max': type_data['price'].max(),
                    'avg': type_data['price'].mean(),
                    'count': len(type_data)
                }
        
        return summary
    
    def get_historical_spreads(self) -> pd.DataFrame:
        """Get historical spread data for charts"""
        if not self.historical_data:
            return pd.DataFrame()
        
        all_spreads = []
        
        for df in self.historical_data:
            spreads_df = self.calculate_spreads(df)
            if not spreads_df.empty:
                all_spreads.append(spreads_df)
        
        if all_spreads:
            return pd.concat(all_spreads, ignore_index=True)
        else:
            return pd.DataFrame()
    
    def filter_viable_offers(self, df: pd.DataFrame, min_amount: float = 100, 
                           min_completion_rate: float = 80) -> pd.DataFrame:
        """Filter offers based on viability criteria"""
        if df.empty:
            return df
        
        filtered = df[
            (df['available_amount'] >= min_amount) &
            (df['completion_rate'] >= min_completion_rate)
        ]
        
        return filtered
    
    def get_arbitrage_opportunities(self, spreads_df: pd.DataFrame, 
                                  min_spread_percentage: float = 0.5) -> pd.DataFrame:
        """Get arbitrage opportunities above minimum spread threshold"""
        if spreads_df.empty:
            return pd.DataFrame()
        
        if 'spread_percentage' in spreads_df.columns:
            opportunities = spreads_df[spreads_df['spread_percentage'] >= min_spread_percentage]
            return opportunities.sort_values('spread_percentage', ascending=False)
        else:
            return pd.DataFrame()


if __name__ == "__main__":
    # Test the processor
    processor = P2PDataProcessor()
    
    # Create sample data for testing
    sample_data = pd.DataFrame([
        {'crypto': 'USDT', 'trade_type': 'BUY', 'price': 3.75, 'merchant_name': 'Merchant1', 'link': 'link1', 'available_amount': 1000, 'platform': 'Binance P2P', 'completion_rate': 95},
        {'crypto': 'USDT', 'trade_type': 'SELL', 'price': 3.70, 'merchant_name': 'Merchant2', 'link': 'link2', 'available_amount': 500, 'platform': 'Binance P2P', 'completion_rate': 90},
    ])
    
    spreads = processor.calculate_spreads(sample_data)
    print("Sample spreads calculation:")
    print(spreads)
