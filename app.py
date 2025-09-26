"""
Streamlit dashboard for P2P market monitoring
"""

import streamlit as st
import pandas as pd
import time
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import asyncio
import threading
from scraper import P2PScraper
from data_processor import P2PDataProcessor
from config import MONITORING_INTERVAL, CRYPTO_CURRENCIES, FIAT_CURRENCY

# Page configuration
st.set_page_config(
    page_title="P2P Market Monitor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'scraper' not in st.session_state:
    st.session_state.scraper = P2PScraper()
if 'processor' not in st.session_state:
    st.session_state.processor = P2PDataProcessor()
if 'last_update' not in st.session_state:
    st.session_state.last_update = None
if 'current_data' not in st.session_state:
    st.session_state.current_data = pd.DataFrame()
if 'spreads_data' not in st.session_state:
    st.session_state.spreads_data = pd.DataFrame()
if 'auto_refresh' not in st.session_state:
    st.session_state.auto_refresh = True

def fetch_data():
    """Fetch new market data"""
    try:
        with st.spinner("Fetching market data..."):
            # Get raw offers data
            raw_data = st.session_state.scraper.get_market_data()
            
            if not raw_data.empty:
                # Add to historical data
                st.session_state.processor.add_data(raw_data)
                
                # Calculate spreads
                spreads = st.session_state.processor.calculate_spreads(raw_data)
                
                # Update session state
                st.session_state.current_data = raw_data
                st.session_state.spreads_data = spreads
                st.session_state.last_update = datetime.now()
                
                return True
            else:
                st.warning("No data retrieved from P2P platforms")
                return False
                
    except Exception as e:
        st.error(f"Error fetching data: {str(e)}")
        return False

def format_currency(amount, currency="PEN"):
    """Format currency with proper symbols"""
    if currency == "PEN":
        return f"S/ {amount:.4f}"
    return f"{amount:.4f} {currency}"

def format_percentage(value):
    """Format percentage with color coding"""
    if value > 1:
        return f"🟢 {value:.2f}%"
    elif value > 0.5:
        return f"🟡 {value:.2f}%"
    else:
        return f"🔴 {value:.2f}%"

def main():
    # Header
    st.title("📊 P2P Market Monitor")
    st.markdown(f"**Real-time monitoring of USDT/USDC spreads with {FIAT_CURRENCY} currency**")
    
    # Sidebar controls
    st.sidebar.header("⚙️ Controls")
    
    # Manual refresh button
    if st.sidebar.button("🔄 Refresh Data", type="primary"):
        fetch_data()
        st.rerun()
    
    # Auto refresh toggle
    auto_refresh = st.sidebar.checkbox("🔄 Auto Refresh (20s)", value=st.session_state.auto_refresh)
    st.session_state.auto_refresh = auto_refresh
    
    # Filters
    st.sidebar.header("🔍 Filters")
    min_spread = st.sidebar.slider("Minimum Spread %", 0.0, 5.0, 0.5, 0.1)
    min_amount = st.sidebar.number_input("Minimum Available Amount", value=100, step=50)
    min_completion_rate = st.sidebar.slider("Minimum Completion Rate %", 0, 100, 80)
    
    # Status section
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.session_state.last_update:
            st.metric(
                "Last Update",
                st.session_state.last_update.strftime("%H:%M:%S"),
                delta=f"{(datetime.now() - st.session_state.last_update).seconds}s ago"
            )
        else:
            st.metric("Last Update", "Never", delta="Click Refresh")
    
    with col2:
        offers_count = len(st.session_state.current_data) if not st.session_state.current_data.empty else 0
        st.metric("Total Offers", offers_count)
    
    with col3:
        spreads_count = len(st.session_state.spreads_data) if not st.session_state.spreads_data.empty else 0
        st.metric("Active Spreads", spreads_count)
    
    # Main content
    if st.session_state.spreads_data.empty:
        st.info("No data available. Click 'Refresh Data' to start monitoring.")
        if st.button("🚀 Start Monitoring", type="primary"):
            fetch_data()
            st.rerun()
    else:
        # Filter spreads based on criteria
        filtered_spreads = st.session_state.processor.get_arbitrage_opportunities(
            st.session_state.spreads_data, 
            min_spread_percentage=min_spread
        )
        
        if not filtered_spreads.empty:
            # Top spread highlight
            st.subheader("🎯 Highest Spread Opportunity")
            top_spread = filtered_spreads.iloc[0]
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric(
                    "Cryptocurrency", 
                    top_spread['crypto'],
                    delta=format_percentage(top_spread['spread_percentage'])
                )
            with col2:
                st.metric(
                    "Buy Price",
                    format_currency(top_spread['buy_price']),
                    delta=f"Available: {top_spread['buy_available']:.0f}"
                )
            with col3:
                st.metric(
                    "Sell Price",
                    format_currency(top_spread['sell_price']),
                    delta=f"Available: {top_spread['sell_available']:.0f}"
                )
            with col4:
                st.metric(
                    "Profit Potential",
                    format_currency(top_spread['spread_absolute']),
                    delta=f"{top_spread['spread_percentage']:.2f}% spread"
                )
            
            # Links to offers
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Buy from:** {top_spread['buy_merchant']} - [{top_spread['buy_platform']}]({top_spread['buy_link']})")
            with col2:
                st.markdown(f"**Sell to:** {top_spread['sell_merchant']} - [{top_spread['sell_platform']}]({top_spread['sell_link']})")
            
            st.divider()
            
            # Spreads table
            st.subheader("📈 Current Spreads")
            
            # Prepare display data
            display_data = filtered_spreads.copy()
            display_data['Buy Price'] = display_data['buy_price'].apply(lambda x: format_currency(x))
            display_data['Sell Price'] = display_data['sell_price'].apply(lambda x: format_currency(x))
            display_data['Spread %'] = display_data['spread_percentage'].apply(lambda x: f"{x:.2f}%")
            display_data['Profit'] = display_data['spread_absolute'].apply(lambda x: format_currency(x))
            
            # Select columns for display
            display_columns = [
                'crypto', 'Buy Price', 'Sell Price', 'Spread %', 'Profit',
                'buy_merchant', 'sell_merchant', 'buy_available', 'sell_available'
            ]
            
            # Rename columns for display
            column_names = {
                'crypto': 'Crypto',
                'buy_merchant': 'Buy Merchant',
                'sell_merchant': 'Sell Merchant',
                'buy_available': 'Buy Available',
                'sell_available': 'Sell Available'
            }
            
            display_df = display_data[display_columns].rename(columns=column_names)
            st.dataframe(display_df, use_container_width=True)
            
            # Charts
            if len(filtered_spreads) > 1:
                st.subheader("📊 Spread Analysis")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Spread comparison chart
                    fig_spreads = px.bar(
                        filtered_spreads,
                        x='crypto',
                        y='spread_percentage',
                        title='Spread Percentage by Cryptocurrency',
                        color='spread_percentage',
                        color_continuous_scale='RdYlGn'
                    )
                    fig_spreads.update_layout(showlegend=False)
                    st.plotly_chart(fig_spreads, use_container_width=True)
                
                with col2:
                    # Price comparison chart
                    price_data = []
                    for _, row in filtered_spreads.iterrows():
                        price_data.append({'Crypto': row['crypto'], 'Price': row['buy_price'], 'Type': 'Buy'})
                        price_data.append({'Crypto': row['crypto'], 'Price': row['sell_price'], 'Type': 'Sell'})
                    
                    price_df = pd.DataFrame(price_data)
                    fig_prices = px.bar(
                        price_df,
                        x='Crypto',
                        y='Price',
                        color='Type',
                        barmode='group',
                        title='Buy vs Sell Prices',
                        color_discrete_map={'Buy': '#ff6b6b', 'Sell': '#4ecdc4'}
                    )
                    st.plotly_chart(fig_prices, use_container_width=True)
            
            # Historical data chart
            historical_spreads = st.session_state.processor.get_historical_spreads()
            if not historical_spreads.empty and len(historical_spreads) > 1:
                st.subheader("📈 Spread History")
                
                fig_history = px.line(
                    historical_spreads,
                    x='timestamp',
                    y='spread_percentage',
                    color='crypto',
                    title='Spread Evolution Over Time',
                    markers=True
                )
                fig_history.update_layout(
                    xaxis_title="Time",
                    yaxis_title="Spread %",
                    hovermode='x unified'
                )
                st.plotly_chart(fig_history, use_container_width=True)
        
        else:
            st.warning(f"No spreads found above {min_spread}% threshold. Try adjusting the filters.")
            
            # Show all available spreads
            if not st.session_state.spreads_data.empty:
                st.subheader("All Available Spreads")
                st.dataframe(st.session_state.spreads_data)
    
    # Auto refresh mechanism
    if st.session_state.auto_refresh and st.session_state.last_update:
        time_since_update = (datetime.now() - st.session_state.last_update).seconds
        if time_since_update >= MONITORING_INTERVAL:
            fetch_data()
            st.rerun()
        else:
            # Show countdown
            remaining = MONITORING_INTERVAL - time_since_update
            st.sidebar.info(f"Next update in: {remaining}s")
            time.sleep(1)
            st.rerun()

if __name__ == "__main__":
    main()
