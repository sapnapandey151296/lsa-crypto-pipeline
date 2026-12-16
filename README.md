# LSA Crypto Pipeline

An automated cryptocurrency ETL (Extract, Transform, Load) data pipeline that fetches real-time market data from the CoinGecko API, cleans and validates the records, and prepares them for downstream storage and dashboard visualization.

## Project Structure

- `src/extract.py`: Fetches cryptocurrency market data from the CoinGecko API and saves raw timestamped JSON files.
- `src/transform.py`: Cleans, normalizes, and validates the extracted market data.
- `src/load.py`: Loads processed data into the target database/storage layer.
- `requirements.txt`: Python dependencies required to run the pipeline.

## Setup & How to Run

1. **Create and activate a virtual environment:**
   ```cmd
   python -m venv .venv
   .venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```cmd
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   Create a `.env` file in the root directory and add your CoinGecko API key:
   ```env
   COINGECKO_API_KEY=your_api_key_here
   ```

4. **Run the extraction step:**
   ```cmd
   python src/extract.py
   ```
