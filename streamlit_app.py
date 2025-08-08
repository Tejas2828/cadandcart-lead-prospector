# streamlit_app.py - Lead Prospecting Scoring System (Optimized Version)

# ==============================================================================
# IMPORTS
# ==============================================================================
import streamlit as st
import pandas as pd
import time
import os
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
import io
import json # <-- Make sure json is imported
import hashlib
from urllib.parse import urlparse
import re
import numpy as np
import pickle

# ==============================================================================
# CONFIGURATION
# ==============================================================================
# Page config
st.set_page_config(
    page_title="Cad and Cart Lead Prospecting",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for theme and styling (No changes here, keeping your beautiful CSS)
st.markdown("""
<style>
    /* Main theme colors based on Cad & Cart logo */
    .main-header {
        background: linear-gradient(90deg, #00C896 0%, #1B9E77 100%);
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        text-align: center;
        color: white;
    }
    
    .score-card {
        background: var(--background-color, #f8f9fa);
        color: var(--text-color, #000000);
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #00C896;
        margin: 10px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Dark theme support */
    @media (prefers-color-scheme: dark) {
        .score-card {
            background: #262730;
            color: #ffffff;
        }
    }
    
    .hot-lead {
        background: linear-gradient(135deg, #ff6b6b, #ff8e8e);
        color: white !important;
        padding: 15px;
        border-radius: 8px;
        text-align: center;
        font-weight: bold;
        margin: 5px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    
    .warm-lead {
        background: linear-gradient(135deg, #feca57, #ff9ff3);
        color: white !important;
        padding: 15px;
        border-radius: 8px;
        text-align: center;
        font-weight: bold;
        margin: 5px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    
    .cold-lead {
        background: linear-gradient(135deg, #48cae4, #00b4d8);
        color: white !important;
        padding: 15px;
        border-radius: 8px;
        text-align: center;
        font-weight: bold;
        margin: 5px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    
    .not-qualified {
        background: linear-gradient(135deg, #6c757d, #495057);
        color: white !important;
        padding: 15px;
        border-radius: 8px;
        text-align: center;
        font-weight: bold;
        margin: 5px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    
    .metric-container {
        background: var(--background-color, white);
        color: var(--text-color, #000000);
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        text-align: center;
    }
    
    /* Dark theme support for metrics */
    @media (prefers-color-scheme: dark) {
        .metric-container {
            background: #262730;
            color: #ffffff;
        }
    }
    
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
    }
    
    /* Tag styling for better visibility */
    .tag-item {
        background: linear-gradient(90deg, #00C896, #1B9E77);
        color: white !important;
        padding: 8px 12px;
        border-radius: 15px;
        margin: 3px;
        display: inline-block;
        font-size: 0.85rem;
        font-weight: 500;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Results text visibility */
    .results-text {
        color: var(--text-color, #000000);
        font-weight: 500;
    }
    
    /* Dark theme support for results text */
    @media (prefers-color-scheme: dark) {
        .results-text {
            color: #ffffff;
        }
    }
    
    /* Custom buttons */
    .stButton > button {
        background: linear-gradient(90deg, #00C896, #1B9E77);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        background: linear-gradient(90deg, #1B9E77, #00C896);
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    /* Progress bar custom styling */
    .stProgress .st-bo {
        background: linear-gradient(90deg, #00C896, #1B9E77);
    }
    
    /* Ensure text visibility in all themes */
    .stMarkdown, .stText {
        color: var(--text-color, inherit) !important;
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# NEW SCORING RULES CONFIGURATION (OPTIMIZED)
# ==============================================================================

# Step 1: Enhanced gatekeeper rule with stricter validation
GATEKEEPER_RULE = {
    "id": "industry_check",
    "description": "Is company in manufacturing, design, or R&D of physical products?",
    "prompt": """Based on the provided website text for '{company_name}', analyze if this company is ACTUALLY involved in manufacturing, designing, or conducting R&D for physical products.

IMPORTANT: Look for specific indicators of physical production:
- Manufacturing facilities, factories, production lines
- Physical parts, components, hardware, machinery
- Assembly, fabrication, machining operations
- Supply chain, inventory, raw materials

REJECT companies that only do:
- Pure software/digital services
- CAD consulting without production
- 3D visualization/rendering services
- Pure design services without manufacturing

The company must have CLEAR evidence of physical product creation or manufacturing capabilities.
Answer with only YES or NO, followed by the PRIMARY INDUSTRY if YES (e.g., "YES - Automotive" or "NO").""",
    "tags_on_success": ["Manufacturing", "Engineering", "R&D"],
}

# Industry classification mapping
INDUSTRY_CLASSIFICATIONS = {
    "automotive": "Automotive",
    "aerospace": "Aerospace", 
    "medical": "Medical/Healthcare",
    "robotics": "Robotics/Automation",
    "electronics": "Electronics",
    "machinery": "Industrial Machinery",
    "consumer": "Consumer Products",
    "packaging": "Packaging",
    "textile": "Textile/Apparel",
    "food": "Food Processing",
    "chemical": "Chemical/Materials",
    "energy": "Energy/Power",
    "construction": "Construction/Building",
    "marine": "Marine/Naval",
    "defense": "Defense/Military"
}

# Step 2: The single, powerful "mega-prompt" for the combined search call
COMBINED_SEARCH_PROMPT = """
Based on a real-time web search for the company '{company_name}', gather the following information.

Your final output MUST be only a single, valid JSON object with the following keys. The values for all keys, except "company_size" and "industry_vertical", must be a boolean (true/false).
- "company_size": A string, must be one of "1-10", "11-200", "201+", or "Unknown".
- "industry_vertical": A string indicating the primary industry vertical (e.g., "Automotive", "Aerospace", "Medical", "Electronics", "Machinery", etc.). Use "General Manufacturing" if unclear.
- "recent_funding": Boolean. True if they received funding in the last 2 years.
- "outsourcing_signal": Boolean. True if they mention outsourcing, contract manufacturing, or supply chain partners.
- "recent_activity": Boolean. True if there is news of new products, prototypes, or partnerships in the last 12 months.
- "manufacturing_supply_search": Boolean. True if a search for the company and 'manufacturing' or 'supply chain' yields positive results.
- "indiamart_justdial_listing": Boolean. True if they are listed on indiamart.com or justdial.com.
- "made_in_india": Boolean. True if they have manufacturing operations in India.
- "media_featured": Boolean. True if they have been featured on a major platform like Shark Tank.

Do not include any text or explanation before or after the JSON object. Just the raw JSON.
"""

# Step 3: Enhanced scoring map with industry classification
SCORING_MAP = {
    # Special handling for company size
    "company_size": {
        "1-10": {"score": 10, "tag": "Size: 1-10 (Startup)"},
        "11-200": {"score": 20, "tag": "Size: 11-200 (SME)"},
        "201+": {"score": 5, "tag": "Size: 201+ (Enterprise)"}
    },
    # Scores and tags for all boolean (true/false) criteria
    "recent_funding": {"score": 10, "tag": "Funding"},
    "outsourcing_signal": {"score": 20, "tag": "Outsourcing Signal"},
    "recent_activity": {"score": 20, "tag": "New Product/Partnership"},
    "manufacturing_supply_search": {"score": 20, "tag": "Manufacturing Focus"},
    "indiamart_justdial_listing": {"score": 20, "tag": "IndiaMart/JustDial Presence"},
    "made_in_india": {"score": 10, "tag": "Made in India"},
    "media_featured": {"score": 10, "tag": "Media Featured"}
}


# ==============================================================================
# PERSISTENT STORAGE FOR COMPANY HISTORY
# ==============================================================================

HISTORY_FILE = "company_history.pkl"
HISTORY_CSV = "company_history.csv"

def load_company_history():
    """Load previously scored companies from persistent storage."""
    try:
        # Try to load from pickle file first (faster)
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, 'rb') as f:
                history_data = pickle.load(f)
                return pd.DataFrame(history_data)
        
        # Fallback to CSV file
        elif os.path.exists(HISTORY_CSV):
            return pd.read_csv(HISTORY_CSV)
        
        else:
            # Return empty DataFrame with required columns
            return pd.DataFrame(columns=['company_hash', 'Company', 'Website', 'Score', 'Category', 'Tags', 'Date_Scored'])
    
    except Exception as e:
        st.warning(f"Could not load company history: {e}")
        return pd.DataFrame(columns=['company_hash', 'Company', 'Website', 'Score', 'Category', 'Tags', 'Date_Scored'])

def save_company_history(df):
    """Save company results to persistent storage."""
    try:
        # Ensure we have the required columns
        if 'Date_Scored' not in df.columns:
            df['Date_Scored'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Save as both pickle (fast) and CSV (human readable backup)
        df.to_pickle(HISTORY_FILE)
        df.to_csv(HISTORY_CSV, index=False)
        
        return True
    except Exception as e:
        st.error(f"Could not save company history: {e}")
        return False

def add_to_company_history(company_name, company_website, score, category, tags):
    """Add a single company to the persistent history."""
    try:
        # Load existing history
        history_df = load_company_history()
        
        # Create new entry
        new_entry = pd.DataFrame({
            'company_hash': [generate_company_hash(company_name, company_website)],
            'Company': [company_name],
            'Website': [company_website],
            'Score': [score],
            'Category': [category],
            'Tags': [', '.join(tags) if isinstance(tags, list) else tags],
            'Date_Scored': [datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
        })
        
        # Append to history
        updated_history = pd.concat([history_df, new_entry], ignore_index=True)
        
        # Remove duplicates (keep latest)
        updated_history = updated_history.drop_duplicates(subset=['company_hash'], keep='last')
        
        # Save updated history
        save_company_history(updated_history)
        
        return True
    except Exception as e:
        st.error(f"Could not add to company history: {e}")
        return False

def check_company_in_history(company_name, company_website):
    """Check if company exists in persistent history."""
    try:
        history_df = load_company_history()
        if history_df.empty:
            return False, None
        
        company_hash = generate_company_hash(company_name, company_website)
        
        if company_hash in history_df['company_hash'].values:
            # Return the existing record
            existing_record = history_df[history_df['company_hash'] == company_hash].iloc[0]
            return True, existing_record
        
        return False, None
    
    except Exception as e:
        st.warning(f"Could not check company history: {e}")
        return False, None

# ==============================================================================
# HELPER FUNCTIONS (Enhanced with new features)
# ==============================================================================

def generate_company_hash(company_name, website):
    """Generate a unique hash for company identification."""
    # Handle NaN, None, or non-string values
    website_str = str(website) if website is not None else ""
    company_str = str(company_name) if company_name is not None else ""
    
    # Handle special pandas values
    if website_str.lower() in ['nan', 'none', 'null', '']:
        website_str = ""
    
    # Extract domain from website for better deduplication
    try:
        if website_str:
            domain = urlparse(website_str).netloc.lower()
            if domain.startswith('www.'):
                domain = domain[4:]
        else:
            domain = ""
    except:
        domain = website_str.lower()
    
    # Create hash from company name + domain
    identifier = f"{company_str.lower().strip()}_{domain}"
    return hashlib.md5(identifier.encode()).hexdigest()[:8]

def check_duplicate_company(company_name, website, existing_df=None):
    """Check if company already exists in current session results OR persistent history."""
    # First check persistent history (across all sessions)
    is_in_history, historical_record = check_company_in_history(company_name, website)
    if is_in_history:
        return True
    
    # Then check current session results
    if existing_df is None or existing_df.empty:
        return False
    
    new_hash = generate_company_hash(company_name, website)
    
    # Check if hash column exists, if not create it
    if 'company_hash' not in existing_df.columns:
        existing_df['company_hash'] = existing_df.apply(
            lambda row: generate_company_hash(row['Company'], row['Website']), axis=1
        )
    
    return new_hash in existing_df['company_hash'].values

def search_indiamart_justdial(company_name):
    """Search for company on IndiaMART and JustDial as fallback for missing websites."""
    try:
        # Search IndiaMART
        indiamart_url = f"https://www.indiamart.com/search.mp?ss={company_name.replace(' ', '+')}"
        justdial_url = f"https://www.justdial.com/search/{company_name.replace(' ', '+')}"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Try IndiaMART first
        try:
            response = requests.get(indiamart_url, headers=headers, timeout=5)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                # Look for company listings
                listings = soup.find_all(['div', 'a'], class_=re.compile(r'company|business|listing'))
                if len(listings) > 0:
                    return f"Found on IndiaMART: {indiamart_url}"
        except:
            pass
        
        # Try JustDial
        try:
            response = requests.get(justdial_url, headers=headers, timeout=5)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                # Look for business listings
                listings = soup.find_all(['div', 'a'], class_=re.compile(r'business|listing|contact'))
                if len(listings) > 0:
                    return f"Found on JustDial: {justdial_url}"
        except:
            pass
        
        return None
    except Exception as e:
        return None

def extract_industry_from_response(gatekeeper_response):
    """Extract industry classification from gatekeeper response."""
    response_upper = gatekeeper_response.upper()
    
    # Look for industry mentions in the response
    for keyword, industry in INDUSTRY_CLASSIFICATIONS.items():
        if keyword.upper() in response_upper:
            return industry
    
    # Check for specific patterns like "YES - Automotive"
    if " - " in response_upper:
        industry_part = response_upper.split(" - ")[1].strip()
        for keyword, industry in INDUSTRY_CLASSIFICATIONS.items():
            if keyword.upper() in industry_part:
                return industry
    
    return "General Manufacturing"

def get_website_text(url):
    """Scrapes the text from a given URL."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        for s in soup(["script", "style", "nav", "footer"]):
            s.decompose()
        return ' '.join(soup.get_text().split())[:2500]
    except requests.exceptions.RequestException as e:
        return None

def analyze_with_perplexity(prompt, api_key):
    """Sends a prompt to the Perplexity API and returns the cleaned text response."""
    try:
        client = OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")
        messages = [
            {"role": "system", "content": "You are a research assistant. Follow instructions precisely."},
            {"role": "user", "content": prompt}
        ]
        response = client.chat.completions.create(model="sonar-pro", messages=messages)
        return response.choices[0].message.content.strip() # Return raw response
    except Exception as e:
        st.error(f"API Error: {e}")
        return "ERROR"

def get_category_from_score(score):
    """Return category based on score."""
    if score >= 80:
        return "🔥 HOT LEAD"
    elif score >= 50:
        return "🟡 WARM LEAD"
    elif score >= 20:
        return "🔵 COLD LEAD"
    else:
        return "❌ NOT QUALIFIED"

def get_category_color_class(category):
    """Return CSS class based on category."""
    if "HOT" in category:
        return "hot-lead"
    elif "WARM" in category:
        return "warm-lead"
    elif "COLD" in category:
        return "cold-lead"
    else:
        return "not-qualified"

@st.cache_data
def to_excel(df):
    """Convert DataFrame to Excel format for download."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Lead Scores')
    processed_data = output.getvalue()
    return processed_data

# ==============================================================================
# NEW OPTIMIZED SCORING FUNCTION
# ==============================================================================

def score_single_prospect_optimized(company_name, company_website, api_key):
    """
    Scores a single prospect using the optimized 2-API-call method with enhanced features.
    """
    total_score = 0
    tags = []
    
    # Placeholders for progress updates
    progress_placeholder = st.empty()
    details_placeholder = st.empty()

    # Check for duplicates first (including historical data)
    is_duplicate, historical_record = check_company_in_history(company_name, company_website)
    if is_duplicate:
        tags.append(f"⚠️ Previously Scored on {historical_record['Date_Scored']}")
        progress_placeholder.empty()
        details_placeholder.empty()
        return historical_record['Score'], [historical_record['Tags']], "🔄 PREVIOUSLY SCORED"

    # Also check current session
    if st.session_state.results_df is not None:
        if check_duplicate_company(company_name, company_website, st.session_state.results_df):
            tags.append("⚠️ Duplicate: Already in current session")
            progress_placeholder.empty()
            details_placeholder.empty()
            return 0, tags, "❌ DUPLICATE ENTRY"

    # Handle empty/missing website with IndiaMART/JustDial fallback
    website_text = None
    if not company_website or company_website.strip() == "":
        progress_placeholder.progress(0.1, text=f"No website found, searching IndiaMART/JustDial for {company_name}...")
        fallback_info = search_indiamart_justdial(company_name)
        if fallback_info:
            tags.append("IndiaMART/JustDial Fallback")
            website_text = f"Company found on business directories: {fallback_info}"
        else:
            tags.append("No Website/Directory Presence")
            progress_placeholder.empty()
            details_placeholder.empty()
            return 0, tags, "❌ NOT QUALIFIED"
    else:
        # --- STEP 1: Gatekeeper Check (API Call #1) ---
        progress_placeholder.progress(0.1, text=f"Step 1/2: Analyzing website content for {company_name}...")
        website_text = get_website_text(company_website)
        if not website_text:
            # Try fallback search
            fallback_info = search_indiamart_justdial(company_name)
            if fallback_info:
                tags.append("Website Error - Used Directory Fallback")
                website_text = f"Company found on business directories: {fallback_info}"
            else:
                return 0, ["Website Error"], "❌ NOT QUALIFIED"

    # Enhanced gatekeeper check with industry classification
    gatekeeper_prompt = GATEKEEPER_RULE['prompt'].format(company_name=company_name)
    analysis_prompt = f"{gatekeeper_prompt}\n\n---WEBSITE TEXT---\n{website_text}"
    gatekeeper_response = analyze_with_perplexity(analysis_prompt, api_key)
    
    if "YES" not in gatekeeper_response.upper():
        tags.append("Disqualified: Not a physical product company")
        progress_placeholder.empty()
        details_placeholder.empty()
        return 0, tags, "❌ NOT QUALIFIED"
    
    # Extract industry classification from gatekeeper response
    industry = extract_industry_from_response(gatekeeper_response)
    tags.extend(GATEKEEPER_RULE.get('tags_on_success', []))
    tags.append(f"Industry: {industry}")
    
    # --- STEP 2: Combined Web Search (API Call #2) ---
    progress_placeholder.progress(0.5, text="Step 2/2: Performing deep web search for all criteria...")
    
    combined_prompt = COMBINED_SEARCH_PROMPT.format(company_name=company_name)
    json_response_str = analyze_with_perplexity(combined_prompt, api_key)
    
    # --- STEP 3: Parse the JSON and Calculate Score ---
    try:
        # Clean the response in case the AI wraps it in markdown
        if "```json" in json_response_str:
            json_response_str = json_response_str.split("```json\n")[1].split("\n```")[0]
        
        results = json.loads(json_response_str)
        
        # Score based on company size
        size = results.get("company_size", "Unknown")
        if size in SCORING_MAP["company_size"]:
            total_score += SCORING_MAP["company_size"][size]["score"]
            tags.append(SCORING_MAP["company_size"][size]["tag"])

        # Add industry vertical tag from AI response
        ai_industry = results.get("industry_vertical", "")
        if ai_industry and ai_industry != "General Manufacturing":
            tags.append(f"Vertical: {ai_industry}")

        # Score the boolean (true/false) criteria
        for key, value in results.items():
            # Check if the key exists in our map and the value is True
            if key in SCORING_MAP and value is True:
                total_score += SCORING_MAP[key]["score"]
                tags.append(SCORING_MAP[key]["tag"])
                
    except (json.JSONDecodeError, IndexError, AttributeError) as e:
        # Add the raw AI response to the error tag for easier debugging
        tags.append(f"Error: AI response was not valid JSON. ({e}) | Raw: {json_response_str[:300]}")
        # Continue with the score accumulated so far

    # --- Finalization ---
    progress_placeholder.empty()
    details_placeholder.empty()
    
    # Save to persistent history
    add_to_company_history(company_name, company_website, total_score, get_category_from_score(total_score), tags)
    
    category = get_category_from_score(total_score)
    return total_score, list(dict.fromkeys(tags)), category

# ==============================================================================
# The rest of the app logic uses the new optimized function
# ==============================================================================

def display_single_prospect_results(company_name, company_website, score, tags, category):
    """Display results for single prospect scoring."""
    st.success("✅ Analysis Complete!")
    
    # Results card
    st.markdown(f"""
    <div class="score-card">
        <h3>📊 Scoring Results for {company_name}</h3>
        <p class="results-text"><strong>Website:</strong> {company_website}</p>
        <p class="results-text"><strong>Total Score:</strong> {score} points</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Category display
    category_class = get_category_color_class(category)
    st.markdown(f'<div class="{category_class}">{category}</div>', unsafe_allow_html=True)
    
    # Tags with better visibility
    if tags:
        st.subheader("🏷️ Tags")
        tags_html = "".join([f'<span class="tag-item">{tag}</span> ' for tag in tags])
        st.markdown(f'<div style="margin: 10px 0;">{tags_html}</div>', unsafe_allow_html=True)
    
    save_key = f"save_result_{hash(company_name + company_website)}"
    button_container = st.container()
    with button_container:
        if st.button("💾 Save to Results", key=save_key, type="secondary"):
            new_result = pd.DataFrame({
                'Company': [company_name], 'Website': [company_website], 'Score': [score],
                'Category': [category], 'Tags': [', '.join(tags)], 'Status': ['Completed']
            })
            if st.session_state.results_df is None:
                st.session_state.results_df = new_result
            else:
                st.session_state.results_df = pd.concat([st.session_state.results_df, new_result], ignore_index=True)
            st.success("✅ Result saved! Check the Results page.")
            time.sleep(1)

def process_mass_upload(api_key, delay_seconds):
    """Process mass upload of prospects using the optimized function with duplicate checking."""
    df = st.session_state.results_df
    total_rows = len(df)
    
    # Add company_hash column if it doesn't exist
    if 'company_hash' not in df.columns:
        df['company_hash'] = df.apply(
            lambda row: generate_company_hash(row['Company'], row['Website']), axis=1
        )
    
    progress_bar = st.progress(0, text="Starting processing...")
    col1, col2, col3, col4 = st.columns(4)
    processed_placeholder = col1.empty()
    errors_placeholder = col2.empty()
    duplicates_placeholder = col3.empty()
    current_placeholder = col4.empty()
    
    processed_count = 0
    error_count = 0
    duplicate_count = 0
    
    for i, row in df.iterrows():
        if st.session_state.stop_processing:
            st.warning("⏹️ Processing stopped by user.")
            break
        
        if row.get('Status') == 'Completed':
            processed_count += 1 # Count pre-completed rows
            continue
        
        progress_bar.progress((i + 1) / total_rows, text=f"Processing {i+1}/{total_rows}: {row['Company']}")
        current_placeholder.write(f"**Current:** {row['Company']}")
        
        try:
            company_name = str(row['Company']).strip()
            company_website = str(row['Website']).strip() if pd.notna(row['Website']) else ""
            
            # Check for duplicates in already processed rows AND historical data
            current_hash = generate_company_hash(company_name, company_website)
            
            # First check historical data
            is_historical, historical_record = check_company_in_history(company_name, company_website)
            if is_historical:
                df.at[i, 'Score'] = historical_record['Score']
                df.at[i, 'Category'] = historical_record['Category']
                df.at[i, 'Tags'] = f"HISTORICAL: Scored on {historical_record['Date_Scored']}"
                df.at[i, 'Status'] = 'Historical'
                df.at[i, 'company_hash'] = current_hash
                processed_count += 1  # Count as processed since we have the result
                continue
            
            # Then check current session duplicates
            already_processed = df.iloc[:i]  # Only check previously processed rows
            if len(already_processed) > 0 and current_hash in already_processed['company_hash'].values:
                # Find the duplicate entry
                duplicate_row = already_processed[already_processed['company_hash'] == current_hash].iloc[0]
                df.at[i, 'Score'] = duplicate_row['Score']
                df.at[i, 'Category'] = duplicate_row['Category']
                df.at[i, 'Tags'] = f"DUPLICATE of {duplicate_row['Company']}"
                df.at[i, 'Status'] = 'Duplicate'
                duplicate_count += 1
                continue
            
            # Handle empty websites or invalid URLs
            if not company_website or company_website.strip() == "" or str(company_website).lower() in ['nan', 'none', 'null']:
                company_website = ""  # Will trigger fallback search
            elif not str(company_website).startswith(('http://', 'https://')):
                # Try to fix common URL issues
                if '.' in str(company_website):
                    company_website = 'https://' + str(company_website)
                else:
                    company_website = ""  # Will trigger fallback search
            
            # <<<--- CALLING THE NEW OPTIMIZED FUNCTION ---<<<
            score, tags, category = score_single_prospect_optimized(company_name, company_website, api_key)
            
            df.at[i, 'Score'] = score
            df.at[i, 'Category'] = category
            df.at[i, 'Tags'] = ', '.join(tags)
            df.at[i, 'company_hash'] = current_hash
            
            if "DUPLICATE ENTRY" in category:
                df.at[i, 'Status'] = 'Duplicate'
                duplicate_count += 1
            elif "PREVIOUSLY SCORED" in category:
                df.at[i, 'Status'] = 'Historical'
                processed_count += 1
            else:
                df.at[i, 'Status'] = 'Completed'
                processed_count += 1
                # Save to persistent history (auto-saved in scoring function)
            
        except Exception as e:
            df.at[i, 'Status'] = 'Error'
            df.at[i, 'Tags'] = f'Error: {str(e)[:100]}'
            error_count += 1
        
        processed_placeholder.metric("✅ Processed", processed_count)
        errors_placeholder.metric("❌ Errors", error_count)
        duplicates_placeholder.metric("🔄 Duplicates", duplicate_count)
        st.session_state.results_df = df.copy()
        time.sleep(delay_seconds)
    
    st.session_state.processing_started = False
    progress_bar.progress(1.0, text="Processing completed!")
    st.success(f"✅ Processing completed! {processed_count} prospects scored, {error_count} errors, {duplicate_count} duplicates.")
    st.info("📊 Navigate to the 'Results' page to view and export your results!")

# ==============================================================================
# SESSION STATE INITIALIZATION
# ==============================================================================
if 'temp_api_keys' not in st.session_state:
    st.session_state.temp_api_keys = {}
if 'stop_processing' not in st.session_state:
    st.session_state.stop_processing = False
if 'processing_started' not in st.session_state:
    st.session_state.processing_started = False
if 'results_df' not in st.session_state:
    st.session_state.results_df = None

# ==============================================================================
# MAIN APP STRUCTURE (No changes in this section)
# ==============================================================================

# Sidebar Configuration
st.sidebar.markdown("""
<div style="text-align: center; padding: 20px;">
    <h1 style="color: #00C896; margin: 0;">Cad and Cart</h1>
    <p style="color: #666; margin: 5px 0;">Lead Prospecting System</p>
</div>
""", unsafe_allow_html=True)
st.sidebar.header("⚙️ Configuration")

permanent_keys = st.secrets.get("api_keys", {})
all_api_keys = {**permanent_keys, **st.session_state.temp_api_keys}
api_key_options = list(all_api_keys.keys())

if not api_key_options:
    st.sidebar.warning("No permanent API keys found. Please add one below.")
    selected_api_key_name = None
else:
    selected_api_key_name = st.sidebar.selectbox("Select Perplexity API Key", options=api_key_options)

with st.sidebar.expander("🔑 Add Temporary API Key"):
    with st.form("new_api_key_form"):
        new_key_name = st.text_input("Key Name")
        new_key_value = st.text_input("Perplexity API Key", type="password")
        submitted = st.form_submit_button("Add Key")
        if submitted:
            if new_key_name and new_key_value:
                st.session_state.temp_api_keys[new_key_name] = new_key_value
                st.toast(f"✅ Added temporary key: {new_key_name}")
                time.sleep(1)
                st.rerun()
            else:
                st.error("Please provide both name and API key.")

delay_seconds = st.sidebar.number_input(
    "Delay Between API Calls (seconds)", min_value=1, max_value=10, value=2, step=1,
    help="Pause between each company analysis to avoid rate limiting."
)

st.sidebar.markdown("---")
st.sidebar.header("📋 Navigation")
page = st.sidebar.radio(
    "Select Page:",
    ["🎯 Generate Scores", "📖 Instructions & Scoring", "📊 Results", "🗂️ Company History"]
)

# ==============================================================================
# PAGE 1: GENERATE SCORES (LOGIC MODIFIED TO CALL OPTIMIZED FUNCTION)
# ==============================================================================
if page == "🎯 Generate Scores":
    st.markdown("""
    <div class="main-header">
        <h1>🎯 Generate Lead Scores</h1>
        <p>Score your prospects using an optimized AI-powered analysis</p>
    </div>
    """, unsafe_allow_html=True)
    
    if not selected_api_key_name:
        st.error("🔑 Please configure your Perplexity API key in the sidebar first!")
        st.stop()
    
    tab1, tab2 = st.tabs(["📄 Mass Upload (CSV/Excel)", "👤 Single Prospect"])
    
    with tab1:
        st.header("📤 Upload Company List")
        uploaded_file = st.file_uploader(
            "Upload CSV or Excel file with company data", type=["csv", "xlsx", "xls"],
            help="File should contain columns: Company, Website"
        )
        if uploaded_file is not None:
            try:
                df = pd.read_csv(uploaded_file) if uploaded_file.name.endswith('.csv') else pd.read_excel(uploaded_file)
                required_columns = ['Company', 'Website']
                if not all(col in df.columns for col in required_columns):
                    st.error(f"❌ Missing required columns: {', '.join(required_columns)}")
                else:
                    st.success(f"✅ File uploaded successfully! Found {len(df)} companies.")
                    st.subheader("📋 Data Preview")
                    st.dataframe(df.head(), use_container_width=True)
                    if 'Score' not in df.columns: df['Score'] = 0
                    if 'Category' not in df.columns: df['Category'] = ''
                    if 'Tags' not in df.columns: df['Tags'] = ''
                    if 'Status' not in df.columns: df['Status'] = 'Pending'
                    if 'company_hash' not in df.columns: df['company_hash'] = ''
                    
                    # Show duplicate analysis (including historical duplicates)
                    if len(df) > 1:
                        temp_df = df.copy()
                        temp_df['temp_hash'] = temp_df.apply(
                            lambda row: generate_company_hash(row['Company'], row['Website']), axis=1
                        )
                        
                        # Check for duplicates within uploaded file
                        file_duplicates = temp_df[temp_df.duplicated(['temp_hash'], keep=False)]
                        
                        # Check for historical duplicates
                        history_df = load_company_history()
                        historical_duplicates = []
                        if not history_df.empty:
                            for _, row in temp_df.iterrows():
                                is_historical, _ = check_company_in_history(row['Company'], row['Website'])
                                if is_historical:
                                    historical_duplicates.append(row)
                        
                        total_duplicates = len(file_duplicates) + len(historical_duplicates)
                        
                        if total_duplicates > 0:
                            st.warning(f"⚠️ Found {len(file_duplicates)} duplicates within file and {len(historical_duplicates)} companies previously scored.")
                            
                            if len(file_duplicates) > 0:
                                with st.expander("View File Duplicates"):
                                    st.dataframe(file_duplicates[['Company', 'Website']], use_container_width=True)
                            
                            if len(historical_duplicates) > 0:
                                with st.expander("View Previously Scored Companies"):
                                    hist_df = pd.DataFrame(historical_duplicates)
                                    st.dataframe(hist_df[['Company', 'Website']], use_container_width=True)
                                    st.info("💡 These companies will be skipped (results retrieved from history)")
                    
                    # Show company history statistics
                    history_df = load_company_history()
                    if not history_df.empty:
                        st.info(f"📊 Historical Database: {len(history_df)} companies previously scored")
                        with st.expander("View Company History"):
                            st.dataframe(history_df[['Company', 'Website', 'Score', 'Category', 'Date_Scored']].tail(20), use_container_width=True)
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("🚀 Start Processing", type="primary", use_container_width=True):
                            st.session_state.processing_started = True
                            st.session_state.stop_processing = False
                            st.session_state.results_df = df.copy()
                            st.rerun()
                    with col2:
                        if st.session_state.processing_started:
                            if st.button("⏹️ Stop Processing", use_container_width=True):
                                st.session_state.stop_processing = True
                    
                    if st.session_state.processing_started and st.session_state.results_df is not None:
                        process_mass_upload(all_api_keys[selected_api_key_name], delay_seconds)
                        
            except Exception as e:
                st.error(f"❌ Error reading file: {str(e)}")
    
    with tab2:
        st.header("👤 Score Single Prospect")
        with st.form("single_prospect_form"):
            col1, col2 = st.columns(2)
            with col1:
                company_name = st.text_input("Company Name *", placeholder="e.g., Acme Manufacturing")
            with col2:
                company_website = st.text_input(
                    "Company Website", 
                    placeholder="https://www.example.com (Leave empty to search IndiaMART/JustDial)",
                    help="If no website is provided, we'll search IndiaMART and JustDial as fallback"
                )
            
            submitted = st.form_submit_button("🎯 Generate Score", type="primary", use_container_width=True)
            if submitted:
                if not company_name:
                    st.error("❌ Please provide at least a company name.")
                else:
                    # Check for duplicates in existing results (including history)
                    is_historical, historical_record = check_company_in_history(company_name, company_website or "")
                    if is_historical:
                        st.warning(f"⚠️ This company was previously scored on {historical_record['Date_Scored']} with score {historical_record['Score']}. Check the Results page or Company History.")
                        st.stop()
                    
                    if st.session_state.results_df is not None:
                        if check_duplicate_company(company_name, company_website or "", st.session_state.results_df):
                            st.warning("⚠️ This company appears to have been scored in the current session. Check the Results page.")
                            st.stop()
                    
                    st.session_state.single_prospect_data = {
                        'company_name': company_name, 
                        'company_website': company_website or "", 
                        'process': True
                    }
                    st.rerun()
        
        if hasattr(st.session_state, 'single_prospect_data') and st.session_state.single_prospect_data.get('process'):
            data = st.session_state.single_prospect_data
            with st.spinner("🔍 Analyzing prospect... This will be quick!"):
                # <<<--- CALLING THE NEW OPTIMIZED FUNCTION ---<<<
                score, tags, category = score_single_prospect_optimized(
                    data['company_name'], data['company_website'], all_api_keys[selected_api_key_name]
                )
            display_single_prospect_results(data['company_name'], data['company_website'], score, tags, category)
            st.session_state.single_prospect_data['process'] = False

# ==============================================================================
# PAGE 2 & 3 (No significant changes, only text updates for clarity)
# ==============================================================================
elif page == "📖 Instructions & Scoring":
    st.markdown("""
    <div class="main-header"><h1>🎯 Lead Prospecting Scoring System</h1><p>AI-powered lead qualification for manufacturing companies</p></div>
    """, unsafe_allow_html=True)
    st.header("📖 How to Use This System")
    st.markdown("""
    This system uses a **2-step AI process** to score leads quickly and cost-effectively:
    1.  **Enhanced Gatekeeper Analysis**: Checks the company's website with stricter validation to ensure it's involved in actual manufacturing, not just design services.
    2.  **Deep Web Search**: Performs comprehensive research on company size, funding, industry vertical, and growth signals.
    
    **New Features:**
    - **Duplicate Detection**: Automatically detects and handles duplicate companies
    - **Zero-Website Handling**: Searches IndiaMART/JustDial for companies without websites
    - **Industry Classification**: Automatically categorizes companies by industry vertical (Automotive, Aerospace, Medical, etc.)
    - **Enhanced Gatekeeper**: Stricter validation to avoid false positives from design-only companies
    """)
    st.header("📊 Detailed Scoring Criteria")
    scoring_data = {
        "Criteria": [
            "Manufacturing/Design/R&D (Enhanced Gatekeeper)", "Company Size: 1-10 employees",
            "Company Size: 11-200 employees", "Company Size: 200+ employees",
            "Recent Funding (last 2 years)", "Outsourcing/Contract Manufacturing",
            "Recent Product/Prototype News", "Manufacturing + Supply Chain Search",
            "IndiaMart/JustDial Presence", "Manufacturing in India", "Media Features (Shark Tank etc.)",
            "Industry Classification", "Duplicate Detection"
        ],
        "Score": ["Pass/Fail", "+10", "+20", "+5", "+10", "+20", "+20", "+20", "+20", "+10", "+10", "Tag Only", "Auto-Handle"],
        "Tags Added": [
            "Manufacturing, Engineering, R&D + Industry", "Size: 1-10 (Startup)", "Size: 11-200 (SME)",
            "Size: 201+ (Enterprise)", "Funding", "Outsourcing Signal", "New Product/Partnership",
            "Manufacturing Focus", "IndiaMart/JustDial Presence", "Made in India", "Media Featured",
            "Industry: [Automotive/Aerospace/etc.]", "Duplicate/Fallback indicators"
        ]
    }
    df_scoring = pd.DataFrame(scoring_data)
    st.dataframe(df_scoring, use_container_width=True, hide_index=True)
    st.header("🎯 Lead Categories")
    col1, col2, col3, col4 = st.columns(4)
    with col1: st.markdown('<div class="hot-lead">🔥 HOT LEAD<br>80+ points</div>', unsafe_allow_html=True)
    with col2: st.markdown('<div class="warm-lead">🟡 WARM LEAD<br>50-79 points</div>', unsafe_allow_html=True)
    with col3: st.markdown('<div class="cold-lead">🔵 COLD LEAD<br>20-49 points</div>', unsafe_allow_html=True)
    with col4: st.markdown('<div class="not-qualified">❌ NOT QUALIFIED<br><20 points</div>', unsafe_allow_html=True)

elif page == "📊 Results":
    st.markdown("""
    <div class="main-header"><h1>📊 Scoring Results</h1><p>View and export your lead scoring results</p></div>
    """, unsafe_allow_html=True)
    if st.session_state.results_df is not None:
        df = st.session_state.results_df
        st.header("📈 Summary")
        completed = len(df[df['Status'] == 'Completed'])
        duplicates = len(df[df['Status'] == 'Duplicate'])
        hot_leads = len(df[df['Category'].str.contains('HOT', na=False)])
        warm_leads = len(df[df['Category'].str.contains('WARM', na=False)])
        cold_leads = len(df[df['Category'].str.contains('COLD', na=False)])
        not_qualified = len(df[df['Category'].str.contains('NOT QUALIFIED', na=False)])
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        with col1: st.metric("Total Processed", completed)
        with col2: st.metric("� Duplicates", duplicates)
        with col3: st.metric("�🔥 Hot Leads", hot_leads)
        with col4: st.metric("🟡 Warm Leads", warm_leads)
        with col5: st.metric("🔵 Cold Leads", cold_leads)
        with col6: st.metric("❌ Not Qualified", not_qualified)
        
        # Industry breakdown
        if 'Tags' in df.columns:
            industry_tags = []
            for tags in df['Tags'].dropna():
                for tag in tags.split(','):
                    if tag.strip().startswith('Industry:') or tag.strip().startswith('Vertical:'):
                        industry_tags.append(tag.strip())
            
            if industry_tags:
                st.header("🏭 Industry Breakdown")
                industry_counts = pd.Series(industry_tags).value_counts()
                col1, col2 = st.columns(2)
                with col1:
                    st.bar_chart(industry_counts)
                with col2:
                    for industry, count in industry_counts.head(10).items():
                        st.metric(industry.replace('Industry: ', '').replace('Vertical: ', ''), count)
        
        st.header("📋 Detailed Results")
        col1, col2, col3 = st.columns(3)
        with col1: category_filter = st.selectbox("Filter by Category", ["All"] + df['Category'].dropna().unique().tolist())
        with col2: status_filter = st.selectbox("Filter by Status", ["All"] + df['Status'].dropna().unique().tolist())
        with col3: 
            # Industry filter
            industry_options = ["All"]
            if 'Tags' in df.columns:
                for tags in df['Tags'].dropna():
                    for tag in tags.split(','):
                        tag = tag.strip()
                        if tag.startswith('Industry:') or tag.startswith('Vertical:'):
                            industry_options.append(tag)
            industry_filter = st.selectbox("Filter by Industry", list(set(industry_options)))
        
        filtered_df = df.copy()
        if category_filter != "All": filtered_df = filtered_df[filtered_df['Category'] == category_filter]
        if status_filter != "All": filtered_df = filtered_df[filtered_df['Status'] == status_filter]
        if industry_filter != "All": 
            filtered_df = filtered_df[filtered_df['Tags'].str.contains(industry_filter, na=False)]
        
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)
        
        st.header("📥 Export Results")
        excel_data = to_excel(df)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.download_button(
            label="📊 Download All Results (Excel)", data=excel_data,
            file_name=f"lead_scores_{timestamp}.xlsx", mime="application/vnd.ms-excel",
            type="primary", use_container_width=True
        )

        if st.button("🗑️ Clear All Results", type="secondary"):
            st.session_state.results_df = None
            st.session_state.processing_started = False
            st.rerun()
    else:
        st.info("📝 No results to display yet. Go to 'Generate Scores' to start scoring prospects!")

elif page == "🗂️ Company History":
    st.markdown("""
    <div class="main-header"><h1>🗂️ Company History</h1><p>View all companies scored across all sessions</p></div>
    """, unsafe_allow_html=True)
    
    history_df = load_company_history()
    
    if not history_df.empty:
        st.header("📊 Historical Statistics")
        col1, col2, col3, col4 = st.columns(4)
        with col1: st.metric("Total Companies", len(history_df))
        with col2: st.metric("Hot Leads", len(history_df[history_df['Category'].str.contains('HOT', na=False)]))
        with col3: st.metric("Warm + Cold", len(history_df[history_df['Category'].str.contains('WARM|COLD', na=False)]))
        with col4: st.metric("Not Qualified", len(history_df[history_df['Category'].str.contains('NOT QUALIFIED', na=False)]))
        
        st.header("🔍 Search & Filter History")
        col1, col2 = st.columns(2)
        with col1:
            search_term = st.text_input("🔍 Search Company Names", placeholder="e.g., Apple, Microsoft")
        with col2:
            date_filter = st.selectbox("📅 Filter by Date", 
                ["All Time"] + sorted(history_df['Date_Scored'].str[:10].unique(), reverse=True))
        
        # Apply filters
        filtered_history = history_df.copy()
        if search_term:
            filtered_history = filtered_history[
                filtered_history['Company'].str.contains(search_term, case=False, na=False)
            ]
        if date_filter != "All Time":
            filtered_history = filtered_history[
                filtered_history['Date_Scored'].str.startswith(date_filter)
            ]
        
        st.header("📋 Company History")
        st.dataframe(filtered_history, use_container_width=True, hide_index=True)
        
        # Export history
        st.header("📥 Export History")
        history_excel = to_excel(history_df)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.download_button(
            label="📊 Download Company History (Excel)", 
            data=history_excel,
            file_name=f"company_history_{timestamp}.xlsx", 
            mime="application/vnd.ms-excel",
            type="primary", 
            use_container_width=True
        )
        
        # Clear history option
        st.header("⚠️ Danger Zone")
        if st.button("🗑️ Clear All History", type="secondary"):
            if st.button("⚠️ Confirm Clear History", type="secondary"):
                try:
                    if os.path.exists(HISTORY_FILE):
                        os.remove(HISTORY_FILE)
                    if os.path.exists(HISTORY_CSV):
                        os.remove(HISTORY_CSV)
                    st.success("✅ Company history cleared!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Error clearing history: {e}")
    else:
        st.info("📝 No company history found. Start scoring companies to build your database!")