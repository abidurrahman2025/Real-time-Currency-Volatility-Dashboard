#!/usr/bin/env python3
"""
Run the Currency Volatility Dashboard
"""

import subprocess
import sys
import os


def install_requirements():
    """Install required packages"""
    requirements = [
        'streamlit',
        'yfinance',
        'pandas',
        'plotly',
        'numpy',
        'ta',
        'seaborn'
    ]

    print("Installing required packages...")
    for package in requirements:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"✓ {package} installed")
        except:
            print(f"✗ Failed to install {package}")


def run_dashboard():
    """Run the Streamlit dashboard"""
    print("\n" + "=" * 50)
    print("Starting Real-time Currency Volatility Dashboard")
    print("=" * 50)
    print("\nThe dashboard will open in your browser automatically.")
    print("If it doesn't open, go to: http://localhost:8501")
    print("\nPress Ctrl+C to stop the dashboard.\n")

    # Run Streamlit
    os.system("streamlit run currency_volatility_dashboard.py")


if __name__ == "__main__":
    # Check if requirements are installed
    try:
        import streamlit
        import yfinance
        import plotly
    except ImportError:
        print("Some packages are missing. Installing...")
        install_requirements()

    # Run dashboard
    run_dashboard()