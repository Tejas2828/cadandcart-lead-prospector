# score_prospect.py

import os
import sys
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
from dotenv import load_dotenv
import csv
from datetime import datetime

# --- 1. Load Configuration & API Key ---
load_dotenv()
api_key = os.getenv("PPLX_API_KEY")
if not api_key:
    print("❌ ERROR: PPLX_API_KEY not found in .env file.")
    sys.exit(1)

# Configure the API client to talk to Perplexity
client = OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")
MODEL_NAME = "sonar-pro" # Excellent for research and web search

# --- 2. Scoring Rules Configuration ---
# This is the "brain" of our application. Modify scores, prompts, and tags here.
SCORING_RULES = [
    {
        "id": "industry_check",
        "description": "Is company in manufacturing, design, or R&D of physical products?",
        "method": "website_analysis",
        "positive_score": 0,
        "tags_on_success": ["Manufacturing", "Engineering", "R&D"],
        "prompt": "Based on the provided website text for '{company_name}', does this company primarily manufacture, design, or conduct R&D for physical parts, products, machines, or any kind of physical components? Answer with only YES or NO.",
        "is_gatekeeper": True, # If this fails, stop processing.
    },
    {
        "id": "company_size",
        "description": "What is the employee count?",
        "method": "search_analysis",
        "prompt": "Based on a web search, what is the employee size of the company '{company_name}'? Find a number from sources like LinkedIn or their official site. Answer with one of these categories: 1-10, 11-200, 201+",
        # Scores and tags are handled specially for this multi-category rule
    },
    {
        "id": "recent_funding",
        "description": "Has the company received recent funding?",
        "method": "search_analysis",
        "positive_score": 10,
        "negative_score": 5, # Score for being bootstrapped
        "tags_on_success": ["Funding"],
        "tags_on_failure": ["Bootstrap"],
        "prompt": "Based on a real-time web search, is there any news or mention of '{company_name}' receiving funding, investment, or raising a financial round in the last 2 years? Answer with only YES or NO.",
    },
    {
        "id": "outsourcing_signal",
        "description": "Any mention of outsourcing, contract manufacturing, or supply chain?",
        "method": "search_analysis",
        "positive_score": 20,
        "tags_on_success": ["Outsourcing Signal", "Supply Chain Focus"],
        "prompt": "Search the web for mentions of '{company_name}' related to 'outsourcing', 'contract manufacturing', 'supply chain partners', or 'procurement'. Does the company seem to engage in or require these services? Answer with only YES or NO.",
    },
    {
        "id": "recent_activity",
        "description": "News about prototypes, new products, partnerships?",
        "method": "search_analysis",
        "positive_score": 20,
        "tags_on_success": ["New Product", "Prototype", "Partnership"],
        "prompt": "Search for recent news (last 12 months) about '{company_name}' announcing new prototypes, new product lines, development milestones, or significant partnerships/MOUs. Is there any such positive activity? Answer with only YES or NO.",
    },
    {
        "id": "manufacturing_supply_search",
        "description": "Google search for manufacturing + supply chain mentions",
        "method": "search_analysis",
        "positive_score": 20,
        "tags_on_success": ["Manufacturing Focus"],
        "prompt": "Search Google for '{company_name}' AND (prototype OR manufacturing OR supply chain). Are there positive mentions of the company being involved in manufacturing, prototypes, or supply chain activities? Answer with only YES or NO.",
    },
    {
        "id": "indiamart_justdial_listing",
        "description": "Is the company listed on IndiaMart or JustDial?",
        "method": "search_analysis",
        "positive_score": 20,
        "tags_on_success": ["IndiaMart Presence", "JustDial Presence"],
        "prompt": "Perform a site-specific search on IndiaMart (site:indiamart.com) and JustDial (site:justdial.com) for the company '{company_name}' or their products. Is the company listed on either of these platforms? Answer with only YES or NO.",
    },
    {
        "id": "made_in_india",
        "description": "Does the company manufacture in India?",
        "method": "search_analysis",
        "positive_score": 10,
        "tags_on_success": ["Made in India"],
        "prompt": "Search for information about '{company_name}' manufacturing operations. Do they manufacture their products in India or have manufacturing facilities in India? Answer with only YES or NO.",
    },
    {
        "id": "media_featured",
        "description": "Company featured on Shark Tank or similar platforms?",
        "method": "search_analysis",
        "positive_score": 10,
        "tags_on_success": ["Media Featured"],
        "prompt": "Search for '{company_name}' being featured on platforms like Shark Tank India, Dragons Den, or other startup/business TV shows or major media platforms. Has the company been featured? Answer with only YES or NO.",
    }
]

# --- 3. Helper Functions ---
def get_website_text(url):
    """Scrapes the text from a given URL."""
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        for s in soup(["script", "style", "nav", "footer"]): s.decompose()
        return ' '.join(soup.get_text().split())[:2500] # Get clean text, limited length
    except requests.exceptions.RequestException as e:
        print(f"   -> Error fetching website: {e}")
        return None

def analyze_with_perplexity(prompt):
    """Sends a prompt to the Perplexity API and returns the cleaned text response."""
    try:
        messages = [{"role": "system", "content": "You are a research assistant. Follow instructions precisely."}, {"role": "user", "content": prompt}]
        response = client.chat.completions.create(model=MODEL_NAME, messages=messages)
        return response.choices[0].message.content.strip().upper()
    except Exception as e:
        print(f"   -> Perplexity API error: {e}")
        return "ERROR"

def create_scoring_table():
    """Creates and displays the scoring criteria table."""
    print("\n" + "="*80)
    print("📋 LEAD PROSPECTING SCORING CRITERIA")
    print("="*80)
    print(f"{'Condition':<40} {'Score':<10} {'Tags'}")
    print("-"*80)
    print(f"{'Manufacturing/Design/R&D (Gatekeeper)':<40} {'Pass/Fail':<10} Manufacturing, Engineering, R&D")
    print(f"{'Company Size: 1-10 employees':<40} {'+10':<10} Size: 1-10 (Startup)")
    print(f"{'Company Size: 11-200 employees':<40} {'+20':<10} Size: 11-200 (SME)")
    print(f"{'Company Size: 200+ employees':<40} {'+5':<10} Size: 201+ (Enterprise)")
    print(f"{'Recent Funding (last 2 years)':<40} {'+10':<10} Funding")
    print(f"{'Bootstrap/No Funding':<40} {'+5':<10} Bootstrap")
    print(f"{'Outsourcing/Contract Manufacturing':<40} {'+20':<10} Outsourcing Signal")
    print(f"{'Recent Product/Prototype News':<40} {'+20':<10} New Product, Prototype")
    print(f"{'Manufacturing + Supply Chain Search':<40} {'+20':<10} Manufacturing Focus")
    print(f"{'IndiaMart/JustDial Presence':<40} {'+20':<10} Platform Presence")
    print(f"{'Manufacturing in India':<40} {'+10':<10} Made in India")
    print(f"{'Media Features (Shark Tank etc.)':<40} {'+10':<10} Media Featured")
    print("="*80)
    print("🎯 SCORING CATEGORIES:")
    print("   🔥 HOT LEAD:     80+ points")
    print("   🟡 WARM LEAD:    50-79 points") 
    print("   🔵 COLD LEAD:    20-49 points")
    print("   ❌ NOT QUALIFIED: <20 points")
    print("="*80)

def save_to_csv(results, filename=None):
    """Save scoring results to CSV file."""
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"lead_scores_{timestamp}.csv"
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['Company', 'Website', 'Score', 'Category', 'Tags']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    
    print(f"✅ Results saved to: {filename}")
    return filename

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

# --- 4. Main Scoring Engine ---
def score_prospect(company_name, company_website):
    """
    Scores a single prospect based on the defined SCORING_RULES.
    """
    total_score = 0
    tags = []
    
    print("\n" + "="*50)
    print(f"🔍 Scoring Prospect: {company_name}")
    print("="*50)

    # --- Initial Website Scrape for Gatekeeper ---
    website_text = get_website_text(company_website)
    if not website_text:
        print("❌ CRITICAL: Could not fetch website text. Cannot proceed.")
        return 0, ["Website Error"]

    # --- Loop through rules and apply logic ---
    for i, rule in enumerate(SCORING_RULES):
        print(f"\n[{i+1}/{len(SCORING_RULES)}] Checking: {rule['description']}")
        
        is_success = False
        final_prompt = rule["prompt"].format(company_name=company_name)

        # Execute based on the defined method
        if rule['method'] == 'website_analysis':
            # Add website text to prompt for analysis
            analysis_prompt = f"{final_prompt}\n\n---WEBSITE TEXT---\n{website_text}"
            response = analyze_with_perplexity(analysis_prompt)
        elif rule['method'] == 'search_analysis':
            response = analyze_with_perplexity(final_prompt)
        
        print(f"   -> AI Response: {response}")

        # Process the response
        if "YES" in response:
            is_success = True

        # Special handling for company size
        if rule['id'] == 'company_size':
            if '1-10' in response:
                total_score += 10
                tags.append("Size: 1-10 (Startup)")
            elif '11-200' in response:
                total_score += 20
                tags.append("Size: 11-200 (SME)")
            elif '201+' in response:
                total_score += 5
                tags.append("Size: 201+ (Enterprise)")
            continue # Move to next rule

        # Standard score and tag handling
        if is_success:
            total_score += rule.get('positive_score', 0)
            tags.extend(rule.get('tags_on_success', []))
            print(f"   -> ✅ SUCCESS. Score +{rule.get('positive_score', 0)}")
        else:
            negative_score = rule.get('negative_score', 0)
            if negative_score > 0:
                total_score += negative_score
                tags.extend(rule.get('tags_on_failure', []))
                print(f"   -> ⚪ NEUTRAL. Score +{negative_score}")
            else:
                print(f"   -> ❌ FAILED.")

        # Gatekeeper check: if it fails, stop all processing
        if rule.get('is_gatekeeper') and not is_success:
            print("\n" + "-"*50)
            print("❌ GATEKEEPER FAILED: Prospect is not a good fit. Stopping analysis.")
            tags.append("Disqualified")
            return 0, tags

    return total_score, list(dict.fromkeys(tags)) # Return unique tags

# --- 5. Run the Application ---
if __name__ == "__main__":
    print("🚀 LEAD PROSPECTING SCORING SYSTEM")
    print("="*60)
    
    # Show scoring criteria
    create_scoring_table()
    
    print("\n📝 OPTIONS:")
    print("1. Score a single prospect")
    print("2. View scoring criteria only")
    
    choice = input("\nSelect option (1 or 2): ").strip()
    
    if choice == "2":
        print("\n✅ Scoring criteria displayed above.")
    elif choice == "1":
        # Get company details from user input
        input_name = input("\nEnter the company name: ").strip()
        input_website = input("Enter the full company website (e.g., https://www.example.com): ").strip()

        if not (input_name and input_website):
            print("❌ Company name and website are required.")
        else:
            final_score, final_tags = score_prospect(input_name, input_website)

            # Print the final report
            print("\n" + "="*60)
            print("✅ PROSPECT SCORING COMPLETE")
            print("="*60)
            print(f"Company: {input_name}")
            print(f"Website: {input_website}")
            print("-"*60)
            print(f"TOTAL SCORE: {final_score}")
            print("-"*60)
            
            # Categorize the prospect based on score
            category = get_category_from_score(final_score)
                
            print(f"PROSPECT CATEGORY: {category}")
            print("-"*60)
            print(f"TAGS: {', '.join(final_tags) if final_tags else 'None'}")
            print("="*60)
            
            # Show scoring breakdown
            print("\n📊 SCORING BREAKDOWN:")
            print("-"*40)
            print("Manufacturing/Design Check: Pass ✅" if "Disqualified" not in final_tags else "Manufacturing/Design Check: Fail ❌")
            for tag in final_tags:
                if "Size:" in tag:
                    print(f"Company Size: {tag}")
                elif tag == "Funding":
                    print("Recent Funding: Yes (+10 points)")
                elif tag == "Bootstrap":
                    print("Funding Status: Bootstrap (+5 points)")
                elif "Outsourcing Signal" in tag:
                    print("Outsourcing Signals: Found (+20 points)")
                elif "New Product" in tag or "Prototype" in tag:
                    print("Recent Product Activity: Found (+20 points)")
                elif "Manufacturing Focus" in tag:
                    print("Manufacturing + Supply Chain: Found (+20 points)")
                elif "IndiaMart" in tag or "JustDial" in tag:
                    print("Platform Presence: Found (+20 points)")
                elif "Made in India" in tag:
                    print("Indian Manufacturing: Yes (+10 points)")
                elif "Media Featured" in tag:
                    print("Media Features: Found (+10 points)")
            print("="*60)
            
            # Ask if user wants to save results
            save_choice = input("\n💾 Save results to CSV? (y/n): ").strip().lower()
            if save_choice == 'y':
                results = [{
                    'Company': input_name,
                    'Website': input_website,
                    'Score': final_score,
                    'Category': category,
                    'Tags': ', '.join(final_tags)
                }]
                save_to_csv(results)
    else:
        print("❌ Invalid option selected.")