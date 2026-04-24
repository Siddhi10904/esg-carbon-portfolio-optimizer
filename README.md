# TERRA - ESG Carbon Command Center

Quantum-powered portfolio optimization & carbon credit intelligence platform for sustainable agriculture.

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Clone or download this repository**
   ```bash
   cd path/to/shalu
   ```

2. **Install required Python packages**
   ```bash
   pip install flask flask-cors pandas numpy openpyxl
   ```

### Running the Application

1. **Start the backend server**
   ```bash
   py api.py
   ```
   
   Or if `py` doesn't work, try:
   ```bash
   python api.py
   ```
   
   Or:
   ```bash
   python3 api.py
   ```

2. **Open the application in your browser**
   - The server will start on `http://127.0.0.1:5000`
   - Open this URL in your web browser (Chrome, Firefox, Edge, etc.)

3. **You should see the message:**
   ```
   Backend Initialized successfully!
   * Running on http://127.0.0.1:5000
   ```

### Stopping the Server

- Press `Ctrl+C` in the terminal where the server is running

## 📁 Project Structure

```
shalu/
├── api.py                          # Flask backend server
├── index.html                      # Frontend application
├── backend/
│   └── src/
│       ├── carbon_marketplace.py   # Carbon credit marketplace
│       ├── carbon_trader.py        # Trading algorithms
│       ├── config.py               # Configuration
│       ├── crop_performance.py     # Crop performance predictor
│       ├── data_loader.py          # Data loading utilities
│       ├── genetic_optimizer.py    # Genetic algorithm optimizer
│       ├── mrv_system.py           # MRV verification system
│       ├── price_forecast.py       # Price forecasting (GBM)
│       ├── quantum_portfolio.py    # Quantum portfolio optimizer
│       └── utils.py                # Utility functions
└── data/
    ├── CROP_BASELINE_EMISSION.xlsx
    ├── CROP_MASTER.xlsx
    ├── INPUT_NORMS.xlsx
    ├── MARKET_DATA.xlsx
    ├── PRACTICE_VARIATIONS.xlsx
    ├── REGIONAL_ADJUSTMENTS.xlsx
    └── RISK_METRICS.xlsx
```

## 🎯 Features

### 1. **Dashboard** - Overview
- Real-time KPI metrics (Portfolio Value, Carbon Credits, ESG Scores)
- Carbon market volume trends
- Market breakdown by type
- Top performing crops
- Live carbon price trends
- **Crop Performance Intelligence** panel with top 12 crops

### 2. **Portfolio Optimizer**
- Multiple optimization algorithms:
  - **SQA** - Simulated Quantum Annealing
  - **Qubit GA** - Qubit Genetic Algorithm
  - **Qutrit GA** - Qutrit Genetic Algorithm
  - **Qudit GA** - Qudit Genetic Algorithm
- Portfolio allocation visualization
- Pareto frontier (Risk vs Return vs ESG)
- Asset allocation table
- Optimization metrics and fitness convergence

### 3. **Carbon Marketplace**
- Browse carbon credit listings
- Filter by status (All, Active, Pending, Sold)
- Search functionality
- Multi-select purchase
- Blockchain retirement simulation

### 4. **Price Forecast**
- Geometric Brownian Motion (GBM) forecasting
- Historical price data
- 30-day forecast with volatility
- Interactive charts

### 5. **MRV System** (Measurement, Reporting, Verification)
- Submit farmer reports for verification
- **Certificate Levels:**
  - 🥇 **Gold**: 70-95% of expected inputs (excellent practices)
  - 🥈 **Silver**: 95-120% of expected inputs (good practices)
  - 🥉 **Bronze**: 120-150% of expected inputs (average practices)
  - ❌ **Rejected**: >150% of expected inputs (poor practices)
- Blockchain certificate generation
- Verification history

### 6. **ESG Scores**
- Environmental, Social, Governance breakdown
- Filter by category
- Crop-wise ESG analysis
- Trend indicators

### 7. **Algorithm Comparison**
- Compare all 4 optimization algorithms side-by-side
- Performance metrics comparison
- Visual comparison charts

## 🔧 Troubleshooting

### Port Already in Use
If you get an error that port 5000 is already in use:

**Windows:**
```bash
netstat -ano | findstr :5000
taskkill /F /PID <PID_NUMBER>
```

**Mac/Linux:**
```bash
lsof -ti:5000 | xargs kill -9
```

### Missing Python Packages
If you get import errors, install the missing packages:
```bash
pip install flask flask-cors pandas numpy openpyxl
```

### Browser Shows "Connection Refused"
- Make sure the server is running (check terminal)
- Verify the URL is `http://127.0.0.1:5000` (not `localhost:5000`)
- Check if any firewall is blocking port 5000

### Data Files Not Found
Make sure all Excel files are in the `data/` folder:
- CROP_BASELINE_EMISSION.xlsx
- CROP_MASTER.xlsx
- INPUT_NORMS.xlsx
- MARKET_DATA.xlsx
- PRACTICE_VARIATIONS.xlsx
- REGIONAL_ADJUSTMENTS.xlsx
- RISK_METRICS.xlsx

## 📊 API Endpoints

- `GET /` - Serve frontend
- `GET /api/dashboard/stats` - Dashboard statistics
- `GET /api/market/stats` - Market statistics
- `GET /api/ticker` - Live ticker data
- `GET /api/portfolio/optimize?algorithm=quantum` - Portfolio optimization
- `GET /api/crops/performance` - Crop performance data
- `GET /api/market/listings` - Carbon credit listings
- `POST /api/market/purchase` - Purchase credits
- `GET /api/forecast/<crop>` - Price forecast
- `POST /api/mrv/verify` - Verify MRV report
- `GET /api/mrv/reports` - MRV verification history
- `GET /api/esg/scores` - ESG scores by crop
- `GET /api/compare/algorithms` - Algorithm comparison

## 🎨 Technology Stack

**Frontend:**
- HTML5, CSS3, JavaScript (Vanilla)
- Chart.js for visualizations
- Responsive design with CSS Grid/Flexbox

**Backend:**
- Python 3.8+
- Flask (Web framework)
- Flask-CORS (Cross-origin support)
- Pandas (Data processing)
- NumPy (Numerical computations)

**Algorithms:**
- Simulated Quantum Annealing (SQA)
- Genetic Algorithms (Qubit, Qutrit, Qudit)
- Geometric Brownian Motion (GBM) for forecasting
- MRV verification system

## 📝 Notes

- This is a development server. For production, use a WSGI server like Gunicorn or uWSGI.
- The quantum optimization uses simulated annealing (classical simulation of quantum behavior).
- All data is loaded from Excel files in the `data/` folder.
- MRV certificates use SHA-256 hashing for blockchain simulation.

## 🤝 Support

If you encounter any issues:
1. Check that all dependencies are installed
2. Verify all data files are present
3. Make sure port 5000 is available
4. Check the terminal for error messages

## 📄 License

This project is for educational and demonstration purposes.

---

**Built with ❤️ for sustainable agriculture and carbon credit intelligence**
