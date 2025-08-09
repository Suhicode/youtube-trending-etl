# YouTube Trending Videos Analytics Dashboard

## 📌 Project Overview

This project is a comprehensive data engineering solution designed to collect, process, and analyze YouTube trending videos data. It provides valuable insights into video performance, engagement metrics, and trending patterns across different regions and categories. The system is built with scalability and automation in mind, making it suitable for both small-scale analysis and large-scale data processing.

### 🎯 Purpose
- Track and analyze trending YouTube videos across different regions
- Understand engagement patterns and video performance metrics
- Provide data-driven insights for content creators and marketers
- Demonstrate end-to-end data pipeline implementation

### 🌟 Key Benefits
- **Data-Driven Decisions**: Make informed decisions based on trending content analysis
- **Competitive Analysis**: Track performance of videos across categories and regions
- **Time-Sensitive Insights**: Identify emerging trends and patterns in near real-time
- **Scalable Architecture**: Built to handle varying data volumes efficiently

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- PostgreSQL 13+
- YouTube Data API v3 key (Get it from [Google Cloud Console](https://console.cloud.google.com/))
- Git (for version control)
- pip (Python package installer)

### Setup

```bash
# Clone and enter project
git clone <repository-url>
cd youtube_trending_etl

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows
# OR
source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

2. **Configure**:
   - Copy and edit the config file:
     ```bash
     cp config/config.example.json config/config.json
     # Edit config.json with your details
     # IMPORTANT: Use "dbname" as the key for your database name, not "name"
     # Example:
     #   "database": {
     #     "host": "localhost",
     #     "port": 5432,
     #     "dbname": "youtube_trending",
     #     "user": "postgres",
     #     "password": "your_password"
     #   }
     ```

3. **Run ETL**:
   ```bash
   python -m scripts.run_etl
   ```

4. **Verify Data**:
   ```bash
   python -m scripts.verify_data
   ```

## 🛠 Features

### 🔄 ETL Pipeline
- **Data Extraction**: Fetches trending videos data from YouTube Data API v3
- **Data Transformation**: Cleans, validates, and structures raw data
  - Handles missing values and data inconsistencies
  - Standardizes metrics across different regions
  - Calculates derived metrics (engagement rates, etc.)
- **Data Loading**: Efficiently loads processed data into PostgreSQL
  - Uses batch processing for better performance
  - Implements proper indexing for fast queries
  - Maintains data integrity with transactions

### 📊 Analytics Dashboard
- **Interactive Visualizations**: Built with Plotly and Streamlit
  - Real-time filtering and data exploration
  - Responsive design for different screen sizes
  - Exportable charts and data
- **Key Metrics**:
  - View counts, likes, comments, and engagement rates
  - Trending patterns over time
  - Category and region-based analysis
  - Channel performance metrics

### ⚙️ Technical Features
- **Modular Architecture**: Separates concerns for maintainability
- **Configuration Management**: Easy setup via JSON configuration
- **Logging & Monitoring**: Comprehensive logging for debugging
- **Error Handling**: Graceful degradation and recovery
- **Data Validation**: Ensures data quality at each pipeline stage

### Data Quality
- **Automatic Data Validation**: Ensures data consistency
- **Error Handling**: Graceful degradation with helpful error messages
- **Data Freshness**: Tracks when data was last updated

## 📊 Interactive Dashboard

### Key Features

#### 📈 Trending Analysis
- **Time-based Trends**: Hourly/daily view of trending videos
- **Adaptive Time Grouping**: Automatically adjusts between hourly and daily views
- **Interactive Filters**: Filter by date range, region, and category

#### 📊 Engagement Metrics
- **Likes & Comments per 1,000 Views**: Standardized engagement metrics
- **Interactive Scatter Plots**: Explore relationships between metrics
- **Summary Statistics**: Quick insights into engagement patterns

#### 🏆 Category & Channel Performance
- **Top Categories**: By video count and engagement
- **Channel Leaderboards**: Identify top performers
- **Engagement Analysis**: Compare likes and comments across channels

### Getting Started

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   pip install SQLAlchemy psycopg2-binary
   ```

2. **Run the dashboard**:
   ```bash
   streamlit run dashboards/streamlit_app.py
   ```

3. **Access the dashboard** in your browser at `http://localhost:8501`

### Dashboard Troubleshooting & Fixes
- If you see **no data** in the dashboard but your ETL loaded data:
  - Make sure your config uses `"dbname"` for the database name.
  - The dashboard now uses SQLAlchemy for database connections (see requirements above).
  - The dashboard is hardcoded to use the `youtube_trending` table.
  - The dashboard automatically maps `published_at` to `publish_time` for compatibility.
- If you see a timezone error ("can't subtract offset-naive and offset-aware datetimes"):
  - The dashboard now uses timezone-aware datetimes for all date calculations.
- If you see a ValueError about tabs or missing columns:
  - The dashboard now safely handles single/missing tabs and missing columns.
- If you see a warning about SQLAlchemy, it is safe to ignore as long as data loads.

## 📂 Project Structure

```
youtube_trending_etl/
├── config/                # Configuration files
│   ├── config.example.json  # Example configuration
│   └── config.json         # Actual configuration (git-ignored)
│
├── dags/                  # Airflow DAG definitions
│   └── youtube_etl_dag.py  # Scheduled ETL workflow
│
├── dashboards/            # Interactive dashboards
│   ├── streamlit_app.py   # Main dashboard application
│   └── assets/            # Static assets (images, styles)
│
├── scripts/               # Core ETL and utility scripts
│   ├── extract.py         # Data extraction from YouTube API
│   ├── transform.py       # Data transformation logic
│   ├── load.py            # Database operations
│   ├── run_etl.py         # Main ETL script
│   ├── verify_data.py     # Data verification
│   ├── check_data_quality.py  # Data quality analysis
│   ├── check_db_structure.py  # Database schema verification
│   └── setup_database.py  # Database initialization
│
└── tests/                 # Test suite
    ├── test_extract.py    # Extraction tests
    ├── test_transform.py  # Transformation tests
    └── test_load.py       # Loading tests
```

## 🔧 Setup Instructions

### 1. Environment Setup
```bash
# Clone the repository
git clone <repository-url>
cd youtube_trending_etl

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# OR
.\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Setup
1. Create a new PostgreSQL database
2. Update the database configuration in `config/config.json`

### 3. Configuration
Copy and edit the configuration file:
```bash
cp config/config.example.json config/config.json
# Edit config.json with your details
```

### 4. Run the ETL Pipeline
```bash
# Run the ETL pipeline
python -m scripts.run_etl

# Verify data was loaded
python -m scripts.verify_data
```

### 5. Start the Dashboard
```bash
streamlit run dashboards/streamlit_app.py
```

## 📊 Dashboard Features

### 1. Trending Analysis
- Visualize trending videos over time
- Filter by date range, region, and category
- Identify peak viewing times

### 2. Engagement Metrics
- Compare likes, comments, and view counts
- Analyze engagement rates
- Identify high-performing content

### 3. Category Insights
- Breakdown of trending videos by category
- Performance metrics across different content types
- Regional category preferences

### 4. Channel Performance
- Top performing channels
- Engagement metrics by channel
- Content strategy analysis

## 🚀 Deployment

### Option 1: Local Development
- Ideal for testing and small-scale analysis
- Run the ETL manually or set up a cron job
- Access dashboard locally at http://localhost:8501

### Option 2: Production Deployment
1. Set up a production database
2. Configure Airflow for scheduling
3. Deploy the dashboard using Streamlit Cloud or similar service
4. Set up monitoring and alerting

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments
- YouTube Data API v3
- Streamlit for the dashboard framework
- Plotly for interactive visualizations
- PostgreSQL for data storage

## 🔧 Configuration

### Database Setup
1. Create a PostgreSQL database
2. Update the `config/config.json` file with your database credentials

### Configuration File
Edit `config/config.json`:

```json
{
  "youtube": {
    "api_key": "YOUR_YOUTUBE_API_KEY",
    "base_url": "https://www.googleapis.com/youtube/v3/"
  },
  "database": {
    "host": "localhost",
    "port": 5432,
    "dbname": "youtube_trending",
    "user": "your_username",
    "password": "your_password"
  },
  "settings": {
    "region_code": "IN",
    "max_results": 50
  }
}
```

## 📊 Data Verification

The `verify_data.py` script helps you check your data:

```bash
# Show table info and sample rows
python -m scripts.verify_data

# Show more rows
python -m scripts.verify_data --rows 10

# Check data quality
python -m scripts.verify_data --check-quality
```

## ⚡ Airflow Setup

1. Install Airflow:
   ```bash
   pip install -r requirements-airflow.txt
   airflow db init
   ```

2. Start services:
   ```bash
   airflow webserver --port 8080 -D
   airflow scheduler -D
   ```

3. Access UI at `http://localhost:8081` and enable the `youtube_trending_etl` DAG

## 📝 License

MIT License - See [LICENSE](LICENSE) for details.
