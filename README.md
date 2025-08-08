# Lead Prospecting Scoring System

A Streamlit application for AI-powered lead qualification and scoring, specifically designed for manufacturing companies.

## Features

### 🎯 Three-Page Structure
1. **Instructions & Scoring** - Detailed guide and scoring criteria
2. **Generate Scores** - Score prospects individually or in bulk
3. **Results** - View, filter, and export scoring results

### 📊 Scoring Capabilities
- **Single Prospect**: Score one company at a time with real-time analysis
- **Mass Upload**: Upload CSV/Excel files for bulk processing
- **AI-Powered Research**: Uses Perplexity AI for web research and analysis
- **Export Options**: Download results in Excel format

### 🔍 Scoring Criteria
The system evaluates prospects based on 9 key criteria:
1. Manufacturing/Design/R&D focus (Gatekeeper)
2. Company size analysis
3. Recent funding activity
4. Outsourcing signals
5. Product development news
6. Manufacturing focus
7. Platform presence (IndiaMart/JustDial)
8. India manufacturing
9. Media features

### 🏷️ Lead Categories
- 🔥 **HOT LEAD**: 80+ points
- 🟡 **WARM LEAD**: 50-79 points
- 🔵 **COLD LEAD**: 20-49 points
- ❌ **NOT QUALIFIED**: <20 points

## Setup Instructions

### Prerequisites
- Python 3.8 or higher
- Perplexity AI API key

### Installation

1. **Clone or Download** the project files to your local machine

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure API Key**
   
   **Option A: Using .env file (Recommended for development)**
   ```bash
   # Copy the example file
   cp .env.example .env
   
   # Edit .env and add your Perplexity API key
   PPLX_API_KEY=your_actual_api_key_here
   ```
   
   **Option B: Using Streamlit secrets (For deployment)**
   ```bash
   # Edit .streamlit/secrets.toml
   [api_keys]
   main = "your_perplexity_api_key_here"
   ```
   
   **Option C: Add temporarily in the app**
   - Use the sidebar option "Add Temporary API Key" in the running app

4. **Run the Application**
   ```bash
   streamlit run streamlit_app.py
   ```

5. **Access the App**
   - Open your browser to `http://localhost:8501`

## Usage Guide

### Getting a Perplexity API Key
1. Visit [Perplexity AI](https://www.perplexity.ai/)
2. Sign up for an account
3. Navigate to API settings
4. Generate a new API key
5. Copy the key and add it to your configuration

### Single Prospect Scoring
1. Navigate to "Generate Scores" page
2. Click "Single Prospect" tab
3. Enter company name and website URL
4. Click "Generate Score"
5. View detailed results and save if needed

### Mass Upload Scoring
1. Prepare a CSV/Excel file with columns: `Company`, `Website`
2. Navigate to "Generate Scores" page
3. Click "Mass Upload" tab
4. Upload your file
5. Review the preview and click "Start Processing"
6. Monitor progress and stop if needed
7. Navigate to "Results" page to view and export

### File Format for Mass Upload
Your CSV/Excel file should have these columns:
```csv
Company,Website
Tata Motors,https://www.tatamotors.com
Mahindra Group,https://www.mahindra.com
Bajaj Auto,https://www.bajajauto.com
```

## Configuration Options

### API Rate Limiting
- Adjust the delay between API calls in the sidebar
- Recommended: 3-5 seconds to avoid rate limits
- Higher delays = more reliable but slower processing

### Scoring Rules Customization
The scoring rules can be modified in the `SCORING_RULES` configuration within the app code. Each rule includes:
- Description and scoring method
- Positive/negative score values
- Success/failure tags
- AI prompts for analysis

## File Structure
```
Lead Prospecting/
├── streamlit_app.py          # Main Streamlit application
├── requirements.txt          # Python dependencies
├── .env.example             # Environment variables template
├── sample_companies.csv     # Sample data for testing
├── .streamlit/
│   └── secrets.toml         # Streamlit secrets configuration
└── README.md               # This file
```

## Troubleshooting

### Common Issues

1. **API Key Not Working**
   - Verify your Perplexity API key is correct
   - Check if you have API credits remaining
   - Ensure the key has proper permissions

2. **Website Scraping Errors**
   - Some websites block scraping
   - The system will mark these as errors and continue
   - Ensure URLs include http:// or https://

3. **Slow Processing**
   - AI analysis takes time (2-5 minutes per company)
   - Increase delay if hitting rate limits
   - Consider processing smaller batches

4. **File Upload Issues**
   - Ensure CSV/Excel has required columns: Company, Website
   - Check for special characters in company names
   - Verify file format is supported (.csv, .xlsx, .xls)

### Performance Tips
- Process companies in smaller batches (10-20 at a time)
- Use appropriate delays between API calls
- Monitor API usage to avoid hitting limits

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the Perplexity AI documentation
3. Ensure all dependencies are properly installed

## License

This project is developed for Cad & Cart internal use.
