import requests
import pandas as pd
from tqdm import tqdm
import logging
import sys
import time

# Configure logging for debugging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("debug.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger()

# FRED API key (provided by user)
FRED_API_KEY = "c5a72611ecba21db507309929d46db1f"


# Function to validate API key
def validate_api_key(api_key):
    if not api_key:
        logger.error("API key is empty. Please provide a valid FRED API key.")
        return False
    return True


# Function to get child categories
def get_child_categories(category_id):
    url = "https://api.stlouisfed.org/fred/category/children"
    params = {
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "category_id": category_id
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        if "categories" not in data:
            logger.warning(f"No categories found for category_id={category_id}")
            return []
        return [cat["id"] for cat in data["categories"]]
    except Exception as e:
        logger.error(f"Error fetching child categories for category_id={category_id}: {e}")
        return []


# Function to fetch indicators for a category
def fetch_indicators_for_category(category_id):
    url = "https://api.stlouisfed.org/fred/category/series"
    params = {
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "category_id": category_id,
        "limit": 1000,
        "offset": 0
    }
    indicators = []

    while True:
        try:
            # Potential Bug: Network issues or timeout
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            logger.debug(f"API request successful, category_id={category_id}, offset={params['offset']}")

            # Potential Bug: Invalid JSON response
            data = response.json()

            # Potential Bug: Missing 'seriess' key
            if "seriess" not in data:
                logger.error(f"API response missing 'seriess' key for category_id={category_id}")
                break

            series = data["seriess"]
            if not series:
                logger.debug(f"No more series found for category_id={category_id}")
                break

            # Extract id and name
            for s in series:
                if "id" not in s or "title" not in s:
                    logger.warning(f"Skipping invalid series: {s}")
                    continue
                indicators.append({
                    "id": s["id"],
                    "name": s["title"]
                })

            params["offset"] += params["limit"]
            logger.debug(f"Fetched {len(indicators)} indicators for category_id={category_id}")
            time.sleep(0.5)  # Avoid rate limiting

        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error for category_id={category_id}: {e}")
            break
        except requests.exceptions.ConnectionError:
            logger.error("Network connection error. Check your internet.")
            break
        except requests.exceptions.Timeout:
            logger.error("Request timed out. Try again later.")
            break
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error for category_id={category_id}: {e}")
            break
        except ValueError as e:
            logger.error(f"JSON decode error for category_id={category_id}: {e}")
            break

    return indicators


# Function to fetch all FRED indicators
def fetch_all_indicators():
    logger.info("Starting to fetch all FRED indicators")

    all_indicators = []
    visited_categories = set()
    categories_to_visit = [0]  # Start with root category

    # Progress bar for categories
    with tqdm(desc="Processing categories", unit="category") as pbar:
        while categories_to_visit:
            category_id = categories_to_visit.pop(0)
            if category_id in visited_categories:
                continue
            visited_categories.add(category_id)

            # Fetch indicators for this category
            indicators = fetch_indicators_for_category(category_id)
            all_indicators.extend(indicators)

            # Get child categories
            child_categories = get_child_categories(category_id)
            categories_to_visit.extend(child_categories)

            pbar.update(1)
            logger.debug(f"Processed category_id={category_id}, total indicators={len(all_indicators)}")

    # Remove duplicates (if any)
    unique_indicators = {ind["id"]: ind for ind in all_indicators}.values()
    logger.info(f"Total unique indicators fetched: {len(unique_indicators)}")
    return list(unique_indicators)


# Function to save indicators to CSV
def save_to_csv(indicators, output_file):
    logger.info(f"Saving indicators to {output_file}")
    try:
        if indicators:
            df = pd.DataFrame(indicators)
            df.to_csv(output_file, index=False)
            logger.info(f"Saved {len(indicators)} indicators to {output_file}")
        else:
            logger.warning("No indicators to save")
    except Exception as e:
        logger.error(f"Error saving CSV: {e}")
        # Potential Bug: File permission issues
        raise


# Main function
def get_fred_indicators():
    logger.info("Starting FRED indicators retrieval")

    # Validate API key
    if not validate_api_key(FRED_API_KEY):
        return

    # Fetch indicators
    print("\n=== Fetching All FRED Indicators Metadata ===")
    indicators = fetch_all_indicators()

    # Save to CSV
    output_file = "fred_indicators.csv"
    save_to_csv(indicators, output_file)

    # Print sample
    if indicators:
        print("\n=== Sample Metadata (first 5 indicators) ===")
        for ind in indicators[:5]:
            print(f"ID: {ind['id']}, Name: {ind['name']}")

    logger.info("Completed FRED indicators retrieval")


# Run the script
if __name__ == "__main__":
    try:
        get_fred_indicators()
    except Exception as e:
        logger.error(f"Program crashed: {e}")
        print(f"Error: Program crashed. Check debug.log for details.")