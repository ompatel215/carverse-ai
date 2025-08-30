from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import openai
from gtts import gTTS
from io import BytesIO
from fastapi.responses import StreamingResponse
import json
import time
import hashlib
import os
from datetime import datetime, timedelta

app = FastAPI()

# CORS for frontend (React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow requests from any domain
    allow_methods=["*"],
    allow_headers=["*"],
)

# OpenAI API key
import os
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")  # Use environment variable

if not OPENAI_API_KEY:
    print("❌ Please set OPENAI_API_KEY environment variable")
    print("Example: export OPENAI_API_KEY='your-api-key-here'")
    exit(1)

# Models for requests
class NarrationRequest(BaseModel):
    car: str
    specs: dict

class TTSRequest(BaseModel):
    text: str

class TrimSelectionRequest(BaseModel):
    car_name: str
    selected_trim: dict

# Simple in-memory cache for AI-generated data
ai_cache = {}

def get_cache_key(car_name, data_type="trims"):
    """Generate a cache key for car data"""
    return hashlib.md5(f"{car_name.lower().strip()}_{data_type}".encode()).hexdigest()

def is_cache_valid(cache_entry, max_age_hours=24):
    """Check if cache entry is still valid"""
    if not cache_entry or 'timestamp' not in cache_entry:
        return False
    cache_time = datetime.fromisoformat(cache_entry['timestamp'])
    return datetime.now() - cache_time < timedelta(hours=max_age_hours)

def cache_ai_data(car_name, data, data_type="trims"):
    """Cache AI-generated data"""
    cache_key = get_cache_key(car_name, data_type)
    ai_cache[cache_key] = {
        'data': data,
        'timestamp': datetime.now().isoformat()
    }
    print(f"💾 Cached AI data for: {car_name} ({data_type})")

def get_cached_ai_data(car_name, data_type="trims"):
    """Get cached AI data if valid"""
    cache_key = get_cache_key(car_name, data_type)
    cache_entry = ai_cache.get(cache_key)
    
    if is_cache_valid(cache_entry):
        print(f"📋 Using cached AI data for: {car_name} ({data_type})")
        return cache_entry['data']
    return None

def generate_comprehensive_car_data_with_ai(car_name):
    """Generate comprehensive car data using OpenAI with smart parsing"""
    try:
        print(f"🤖 Generating comprehensive car data for: {car_name}")
        
        # Check cache first
        cached_data = get_cached_ai_data(car_name, "comprehensive")
        if cached_data:
            return cached_data
        
        # Parse car name intelligently
        parts = car_name.split()
        make = "Unknown"
        model = car_name
        year = None
        
        # Handle year at start (e.g., "2024 Mercedes GLE")
        if parts and parts[0].isdigit() and len(parts[0]) == 4:
            year = parts[0]
            if len(parts) > 1:
                make = parts[1].upper()
                model = " ".join(parts[2:])
        # Handle year at end (e.g., "Mercedes GLE 2024")
        elif parts and parts[-1].isdigit() and len(parts[-1]) == 4:
            year = parts[-1]
            make = parts[0].upper()
            model = " ".join(parts[1:-1])
        else:
            # No year specified, use current year
            year = str(datetime.now().year)
            if len(parts) > 0:
                make = parts[0].upper()
                model = " ".join(parts[1:]) if len(parts) > 1 else car_name
        
        # Create comprehensive prompt using the exact format that works
        prompt = f"""You are a car database. When I give you a car make and model, return all available years and trims of that car in strict JSON format. Each JSON object must include: - make - model - year - trim name - engine power (PS) - engine cylinders - top speed (kph) - zero_to_100_kph (seconds) - data_source (always "AI") Do not include extra text, only valid JSON. If data is missing, use "Not Available".

Car: {car_name}"""
        
        try:
            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a vehicle expert. Provide accurate, comprehensive vehicle specifications in JSON format only. Use the actual, real-world trim names for each specific vehicle. Provide realistic specifications - do not use 'Unknown' values. Include ALL available trims and years with accurate specifications."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.1
            )
            
            ai_response = response.choices[0].message.content.strip()
            print(f"🤖 OpenAI comprehensive response received for: {car_name}")
            
            # Clean up the response (remove markdown formatting if present)
            if ai_response.startswith("```json"):
                ai_response = ai_response[7:]  # Remove ```json
            if ai_response.endswith("```"):
                ai_response = ai_response[:-3]  # Remove ```
            ai_response = ai_response.strip()
            
            # Parse JSON response
            try:
                comprehensive_data = json.loads(ai_response)
                
                # Handle the new direct array format
                if isinstance(comprehensive_data, list) and len(comprehensive_data) > 0:
                    # Convert to the expected format for multiple trims
                    all_trims = []
                    for trim_data in comprehensive_data:
                        # Map the new field names to our expected format
                        trim = {
                            "make": trim_data.get("make", make),
                            "model": trim_data.get("model", model),
                            "year": str(trim_data.get("year", "Unknown")),
                            "trim_name": trim_data.get("trim name", trim_data.get("trim_name", "Base")),
                            "engine_power_ps": str(trim_data.get("engine power (PS)", trim_data.get("engine power", trim_data.get("engine_power_ps", "Unknown")))),
                            "engine_cylinders": str(trim_data.get("engine cylinders", trim_data.get("engine_cylinders", "Unknown"))),
                            "top_speed_kph": str(trim_data.get("top speed (kph)", trim_data.get("top speed", trim_data.get("top_speed_kph", "Unknown")))),
                            "zero_to_100_kph": str(trim_data.get("zero_to_100_kph", trim_data.get("zero to 100 kph", trim_data.get("zero_to_100_kph", "Unknown")))),
                            "engine_displacement": "Unknown",
                            "fuel_type": "Unknown",
                            "transmission": "Unknown",
                            "drivetrain": "Unknown",
                            "data_source": trim_data.get("data_source", "AI")
                        }
                        all_trims.append(trim)
                    
                    result = {
                        "multiple_trims": True,
                        "trims": all_trims,
                        "data_source": "OpenAI Generated Comprehensive"
                    }
                    
                    # Cache the result
                    cache_ai_data(car_name, result, "comprehensive")
                    print(f"✅ Generated {len(all_trims)} trims for: {car_name}")
                    return result
                    
            except json.JSONDecodeError as e:
                print(f"❌ OpenAI response not valid JSON: {e}")
                
        except Exception as e:
            print(f"❌ OpenAI comprehensive generation failed: {e}")
            
    except Exception as e:
        print(f"❌ Error in generate_comprehensive_car_data_with_ai: {e}")
    
    return None

def generate_single_car_specs_with_ai(car_name):
    """Generate single car specifications when no trims are needed"""
    try:
        print(f"🤖 Generating single car specs for: {car_name}")
        
        # Check cache first
        cached_data = get_cached_ai_data(car_name, "single")
        if cached_data:
            return cached_data
        
        # Parse car name
        parts = car_name.split()
        make = parts[0].upper() if len(parts) > 0 else "Unknown"
        model = " ".join(parts[1:]) if len(parts) > 1 else car_name
        
        # Handle year if present
        year = str(datetime.now().year)
        if parts[0].isdigit() and len(parts[0]) == 4:
            year = parts[0]
            make = parts[1].upper() if len(parts) > 1 else "Unknown"
            model = " ".join(parts[2:]) if len(parts) > 2 else car_name
        
        prompt = f"""Given the vehicle: {car_name}

Please provide complete specifications in JSON format. Include:
- make: manufacturer
- model: model name  
- year: model year
- trim_name: specific trim
- engine_power_ps: horsepower (be accurate and realistic)
- engine_cylinders: number of cylinders (or "Electric" for EVs)
- top_speed_kph: top speed in km/h (be realistic, most cars are 200-350 km/h)
- zero_to_100_kph: 0-100 km/h time in seconds (be accurate, most cars are 3-10 seconds)
- engine_displacement: engine size (e.g., "4.0L V8", "2.0L I4", "Electric")
- fuel_type: fuel type (e.g., "Premium Unleaded", "Regular Unleaded", "Electric", "Hybrid")
- transmission: transmission type (e.g., "8-Speed Automatic", "6-Speed Manual", "CVT", "Single-Speed")
- drivetrain: drivetrain type (e.g., "All-Wheel Drive", "Rear-Wheel Drive", "Front-Wheel Drive")

Return ONLY a JSON object. For example:
{{
  "make": "{make}",
  "model": "{model}",
  "year": "{year}",
  "trim_name": "Base",
  "engine_power_ps": "255",
  "engine_cylinders": "4",
  "top_speed_kph": "250",
  "zero_to_100_kph": "6.0",
  "engine_displacement": "2.0L I4",
  "fuel_type": "Premium Unleaded",
  "transmission": "9-Speed Automatic",
  "drivetrain": "All-Wheel Drive",
  "data_source": "OpenAI Generated"
}}"""
        
        try:
            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a vehicle expert. Provide accurate and complete specifications in JSON format only."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.1
            )
            
            ai_response = response.choices[0].message.content.strip()
            print(f"🤖 OpenAI single specs response: {ai_response}")
            
            try:
                specs_data = json.loads(ai_response)
                if isinstance(specs_data, dict):
                    # Cache the result
                    cache_ai_data(car_name, specs_data, "single")
                    print(f"✅ Successfully generated single car specs with OpenAI")
                    return specs_data
                    
            except json.JSONDecodeError as e:
                print(f"❌ OpenAI response not valid JSON: {e}")
                
        except Exception as e:
            print(f"❌ OpenAI single specs generation failed: {e}")
            
    except Exception as e:
        print(f"❌ Error in generate_single_car_specs_with_ai: {e}")
    
    return None


def generate_trims_with_ai(car_name):
    """Generate available trims and years for a car using OpenAI"""
    try:
        print(f"🤖 Generating trims with OpenAI for: {car_name}")
        
        # Parse car name to extract make, model, and year if provided
        parts = car_name.split()
        make = parts[0].upper() if len(parts) > 0 else "Unknown"
        model = " ".join(parts[1:]) if len(parts) > 1 else car_name
        
        # Check if year is provided
        provided_year = None
        if parts[0].isdigit() and len(parts) > 1:
            provided_year = parts[0]
            make = parts[1].upper()
            model = " ".join(parts[2:]) if len(parts) > 2 else car_name
        
        # Create prompt for OpenAI
        if provided_year:
            prompt = f"""Given the vehicle: {make} {model} from year {provided_year}

Please provide a JSON array of available trims for this specific year. Each trim should include:
- year: "{provided_year}"
- trim_name: the specific trim name (e.g., "Base", "Sport", "Premium", "AMG", "M", "S", etc.)
- engine_power_ps: horsepower (be accurate and realistic)
- engine_cylinders: number of cylinders (or "Electric" for EVs)
- top_speed_kph: top speed in km/h (be realistic, most cars are 200-350 km/h)
- zero_to_100_kph: 0-100 km/h time in seconds (be accurate, most cars are 3-10 seconds)

Consider the vehicle type:
- Sports cars: Higher horsepower, faster acceleration, higher top speeds
- SUVs: Moderate horsepower, slower acceleration, lower top speeds
- Luxury cars: Good balance of power and comfort
- Electric vehicles: High torque, fast acceleration, moderate top speeds

Return ONLY a JSON array. For example:
[
  {{
    "make": "{make}",
    "model": "{model}",
    "year": "{provided_year}",
    "trim_name": "Base",
    "engine_power_ps": "500",
    "engine_cylinders": "8",
    "top_speed_kph": "300",
    "zero_to_100_kph": "4.0",
    "data_source": "OpenAI Generated"
  }}
]"""
        else:
            prompt = f"""You are a car database. When I give you a car make and model, return all available years and trims of that car in strict JSON format. Each JSON object must include: - make - model - year - trim name - engine power (PS) - engine cylinders - top speed (kph) - zero_to_100_kph (seconds) - data_source (always "AI") Do not include extra text, only valid JSON. If data is missing, use "Not Available".

Car: {make} {model}"""
        
        try:
            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a vehicle expert. Provide accurate trim information in JSON format only. Use the actual, real-world trim names for each specific vehicle. Do not use generic names like 'Base' or 'Sport'. Include ALL available trims and years with accurate specifications."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.1
            )
            
            ai_response = response.choices[0].message.content.strip()
            print(f"🤖 OpenAI trim generation response: {ai_response}")
            
            # Try to parse JSON response
            try:
                trims_data = json.loads(ai_response)
                if isinstance(trims_data, list) and len(trims_data) > 0:
                    print(f"✅ Successfully generated {len(trims_data)} trims with OpenAI")
                    return trims_data
                else:
                    print(f"❌ OpenAI response not a valid trim list")
                    
            except json.JSONDecodeError as e:
                print(f"❌ OpenAI response not valid JSON: {e}")
                
        except Exception as e:
            print(f"❌ OpenAI trim generation failed: {e}")
            
    except Exception as e:
        print(f"❌ Error in generate_trims_with_ai: {e}")
    
    return None

def generate_complete_specs_with_ai(car_name):
    """Generate complete specifications for a car using OpenAI"""
    try:
        print(f"🤖 Generating complete specs with OpenAI for: {car_name}")
        
        # Parse car name
        parts = car_name.split()
        make = parts[0].upper() if len(parts) > 0 else "Unknown"
        model = " ".join(parts[1:]) if len(parts) > 1 else car_name
        
        # Check if year is provided
        provided_year = None
        if parts[0].isdigit() and len(parts) > 1:
            provided_year = parts[0]
            make = parts[1].upper()
            model = " ".join(parts[2:]) if len(parts) > 2 else car_name
        
        # Create prompt for OpenAI
        prompt = f"""Given the vehicle: {car_name}

Please provide complete specifications in JSON format. Include:
- make: manufacturer
- model: model name
- year: model year
- trim_name: specific trim
- engine_power_ps: horsepower (be accurate and realistic)
- engine_cylinders: number of cylinders (or "Electric" for EVs)
- top_speed_kph: top speed in km/h (be realistic, most cars are 200-350 km/h)
- zero_to_100_kph: 0-100 km/h time in seconds (be accurate, most cars are 3-10 seconds)
- engine_displacement: engine size (e.g., "4.0L V8", "2.0L I4", "Electric")
- fuel_type: fuel type (e.g., "Premium Unleaded", "Regular Unleaded", "Electric", "Hybrid")
- transmission: transmission type (e.g., "8-Speed Automatic", "6-Speed Manual", "CVT", "Single-Speed")
- drivetrain: drivetrain type (e.g., "All-Wheel Drive", "Rear-Wheel Drive", "Front-Wheel Drive")

Consider the vehicle type and provide realistic specifications:
- Sports cars: Higher horsepower, faster acceleration, higher top speeds
- SUVs: Moderate horsepower, slower acceleration, lower top speeds
- Luxury cars: Good balance of power and comfort
- Electric vehicles: High torque, fast acceleration, moderate top speeds

Return ONLY a JSON object. For example:
{{
  "make": "{make}",
  "model": "{model}",
  "year": "{provided_year or '2024'}",
  "trim_name": "Base",
  "engine_power_ps": "500",
  "engine_cylinders": "8",
  "top_speed_kph": "300",
  "zero_to_100_kph": "4.0",
  "engine_displacement": "4.0L V8",
  "fuel_type": "Premium Unleaded",
  "transmission": "8-Speed Automatic",
  "drivetrain": "All-Wheel Drive",
  "data_source": "OpenAI Generated Complete Specs"
}}"""
        
        try:
            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a vehicle expert. Provide accurate and complete specifications in JSON format only."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.1
            )
            
            ai_response = response.choices[0].message.content.strip()
            print(f"🤖 OpenAI complete specs response: {ai_response}")
            
            # Try to parse JSON response
            try:
                specs_data = json.loads(ai_response)
                if isinstance(specs_data, dict):
                    print(f"✅ Successfully generated complete specs with OpenAI")
                    return specs_data
                else:
                    print(f"❌ OpenAI response not a valid specs object")
                    
            except json.JSONDecodeError as e:
                print(f"❌ OpenAI response not valid JSON: {e}")
                
        except Exception as e:
            print(f"❌ OpenAI complete specs generation failed: {e}")
            
    except Exception as e:
        print(f"❌ Error in generate_complete_specs_with_ai: {e}")
    
    return None



def get_car_data_from_multiple_sources(car_name):
    """Get car data from APIs and enhance with AI"""
    car_data = {}
    
    # 1. CarQuery API (primary source)
    try:
        url = f"https://www.carqueryapi.com/api/0.3/?cmd=getTrims&keyword={car_name}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://www.carqueryapi.com/'
        }
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            data = res.json()
            if "Trims" in data and len(data["Trims"]) > 0:
                car_data.update(data["Trims"][0])
                print(f"✅ CarQuery data found for: {car_name}")
    except Exception as e:
        print(f"❌ CarQuery API failed: {e}")
    
    # 2. NHTSA API (government database)
    try:
        make = car_name.split()[0].upper()
        search_url = f"https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMake/{make}?format=json"
        res = requests.get(search_url, timeout=10)
        if res.status_code == 200:
            models = res.json().get("Results", [])
            for model in models:
                model_name = model.get("Model_Name", "").lower()
                if any(word in model_name for word in car_name.lower().split()[1:]):
                    if not car_data.get("model_name"):
                        car_data["model_name"] = model.get("Model_Name")
                    if not car_data.get("make_display"):
                        car_data["make_display"] = make
                    print(f"✅ NHTSA data found for: {car_name}")
                    break
    except Exception as e:
        print(f"❌ NHTSA API failed: {e}")
    
    return car_data

def get_comprehensive_car_specs(car_name):
    """Get comprehensive car specs using APIs + AI enhancement"""
    print(f"🔍 Getting comprehensive specs for: {car_name}")
    
    # First, try to get available trims from CarQuery API
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://www.carqueryapi.com/'
        }
        
        # Try to get trims for the car
        url = f"https://www.carqueryapi.com/api/0.3/?cmd=getTrims&keyword={car_name}"
        res = requests.get(url, headers=headers, timeout=10)
        
        if res.status_code == 200:
            text = res.text.strip()
            if text and text != "":
                # Remove callback wrapper if present
                if text.startswith("?(") and text.endswith(")"):
                    text = text[2:-1]
                elif text.startswith("(") and text.endswith(")"):
                    text = text[1:-1]
                
                try:
                    data = json.loads(text)
                    if "Trims" in data and len(data["Trims"]) > 1:
                        print(f"🎯 Found {len(data['Trims'])} trims for: {car_name}")
                        
                        # Group trims by year and trim name
                        trim_groups = {}
                        for trim in data["Trims"]:
                            year = trim.get("model_year", "Unknown")
                            trim_name = trim.get("model_trim", "Base")
                            key = f"{year}_{trim_name}"
                            
                            if key not in trim_groups:
                                trim_groups[key] = {
                                    "make": trim.get("model_make_id", "Unknown"),
                                    "model": trim.get("model_name", car_name),
                                    "year": year,
                                    "trim_name": trim_name,
                                    "engine_power_ps": trim.get("model_engine_power_ps", "Unknown"),
                                    "engine_cylinders": trim.get("model_engine_cyl", "Unknown"),
                                    "top_speed_kph": trim.get("model_top_speed_kph", "Unknown"),
                                    "zero_to_100_kph": trim.get("model_0_to_100_kph", "Unknown"),
                                    "data_source": "CarQuery API - Multiple Trims"
                                }
                        
                        # Convert to list
                        available_trims = list(trim_groups.values())
                        
                        if len(available_trims) > 1:
                            return {
                                "multiple_trims": True,
                                "trims": available_trims
                            }
                        
                except json.JSONDecodeError:
                    pass
    except Exception as e:
        print(f"❌ Error checking for multiple trims: {e}")
    
    # If API doesn't have trims, try OpenAI to generate trims
    print(f"🤖 API didn't find trims, trying OpenAI to generate trims for: {car_name}")
    ai_generated_trims = generate_trims_with_ai(car_name)
    
    if ai_generated_trims and len(ai_generated_trims) > 1:
        print(f"🎯 OpenAI generated {len(ai_generated_trims)} trims for: {car_name}")
        return {
            "multiple_trims": True,
            "trims": ai_generated_trims,
            "data_source": "OpenAI Generated Trims"
        }
    
    # If no multiple trims found, proceed with single car data
    car_data = get_car_data_from_multiple_sources(car_name)
    
    # Always create specs, even if APIs fail
    if car_data:
        print(f"✅ API data found for: {car_name}")
        # Extract make and model from car name if not found
        make = car_data.get("make_display", car_data.get("model_make_id", car_name.split()[0].upper()))
        model = car_data.get("model_name", " ".join(car_name.split()[1:]))
    else:
        print(f"⚠️ No API data found for: {car_name}, using AI-only approach")
        # Extract make and model from car name with better parsing for trucks/SUVs
        parts = car_name.split()
        if len(parts) >= 2:
            # Handle cases like "2024 BMW X6" or "Ford F-150 Raptor"
            if parts[0].isdigit():  # Year at start
                make = parts[1].upper()
                model = " ".join(parts[2:])
            else:
                make = parts[0].upper()
                model = " ".join(parts[1:])
        else:
            make = parts[0].upper() if len(parts) > 0 else "Unknown"
            model = car_name
    
    # Convert to our format
    specs = {
        "make": make,
        "model": model,
        "year": car_data.get("model_year", "Unknown") if car_data else "Unknown",
        "engine_power_ps": car_data.get("model_engine_power_ps", "Unknown") if car_data else "Unknown",
        "engine_cylinders": car_data.get("model_engine_cyl", "Unknown") if car_data else "Unknown",
        "top_speed_kph": car_data.get("model_top_speed_kph", "Unknown") if car_data else "Unknown",
        "zero_to_100_kph": car_data.get("model_0_to_100_kph", "Unknown") if car_data else "Unknown",
        "engine_displacement": car_data.get("model_engine_displacement", "Unknown") if car_data else "Unknown",
        "fuel_type": car_data.get("model_engine_fuel", "Unknown") if car_data else "Unknown",
        "transmission": car_data.get("model_transmission_type", "Unknown") if car_data else "Unknown",
        "drivetrain": car_data.get("model_drive", "Unknown") if car_data else "Unknown",
        "data_source": "API + AI Enhancement" if car_data else "AI Enhancement Only"
    }
    
    # Check if we have meaningful data from APIs
    has_meaningful_data = (
        car_data and 
        car_data.get("model_engine_power_ps") and 
        car_data.get("model_engine_power_ps") != "Unknown" and
        car_data.get("model_top_speed_kph") and 
        car_data.get("model_top_speed_kph") != "Unknown"
    )
    
    if not has_meaningful_data:
        print(f"⚠️ No meaningful API data found, forcing AI generation for: {car_name}")
        # Force AI generation when APIs don't provide meaningful data
        ai_comprehensive_data = generate_comprehensive_car_data_with_ai(car_name)
        if ai_comprehensive_data:
            print(f"✅ AI generated comprehensive data for: {car_name}")
            return ai_comprehensive_data
    
    print(f"📊 Final specs: {specs}")
    return specs

# Endpoint: Process selected trim
@app.post("/process_trim_selection")
def process_trim_selection(req: TrimSelectionRequest):
    try:
        print(f"🎯 Processing selected trim for: {req.car_name}")
        
        # Get the selected trim data
        selected_trim = req.selected_trim
        
        # Check if we need to enhance the selected trim with AI
        needs_enhancement = (
            selected_trim.get("engine_power_ps") == "Unknown" or
            selected_trim.get("top_speed_kph") == "Unknown" or
            selected_trim.get("zero_to_100_kph") == "Unknown" or
            selected_trim.get("engine_displacement") == "Unknown" or
            selected_trim.get("fuel_type") == "Unknown" or
            selected_trim.get("transmission") == "Unknown" or
            selected_trim.get("drivetrain") == "Unknown"
        )
        
        if needs_enhancement:
            print(f"🤖 Enhancing selected trim with AI for: {req.car_name}")
            
            # Create a specific car name for the selected trim
            specific_car_name = f"{selected_trim['year']} {selected_trim['make']} {selected_trim['model']} {selected_trim['trim_name']}"
            
            # Try to get enhanced specs
            enhanced_specs = generate_single_car_specs_with_ai(specific_car_name)
            
            if enhanced_specs:
                # Merge the enhanced specs with the selected trim data
                for key, value in enhanced_specs.items():
                    if key not in selected_trim or selected_trim[key] == "Unknown":
                        selected_trim[key] = value
                
                selected_trim["data_source"] = f"{selected_trim.get('data_source', 'Unknown')} + AI Enhanced"
                print(f"✅ Enhanced trim specs: {selected_trim}")
                return selected_trim
        
        print(f"✅ Returning selected trim specs: {selected_trim}")
        return selected_trim
        
    except Exception as e:
        print(f"❌ Error processing trim selection: {e}")
        return {
            "error": "Failed to process trim selection",
            "details": str(e)
        }

# Endpoint: Generate AI narration
@app.post("/generate_narration")
def generate_narration(req: NarrationRequest):
    try:
        prompt = f"Write a Top Gear-style short narration about the {req.car} using these specs: {req.specs}"
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a Top Gear style vehicle reviewer specializing in cars, trucks, SUVs, and all vehicle types. Use enthusiastic, passionate language like Jeremy Clarkson."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=200
        )
        narration = response.choices[0].message.content.strip()
        return {"narration": narration}
    except Exception as e:
        # Fallback narration if OpenAI fails
        fallback_narration = f"The {req.car} is absolutely brilliant! With {req.specs.get('engine_power_ps', '300')} horsepower and a 0-100 time of {req.specs.get('zero_to_100_kph', '5.0')} seconds, this car is simply magnificent. It's got the power, the style, and the performance that makes driving enthusiasts weak at the knees."
        return {"narration": fallback_narration}

# Endpoint: Text to speech
@app.post("/text_to_speech")
def text_to_speech(req: TTSRequest):
    try:
        # Use a single, consistent voice for Top Gear style
        voice = "echo"  # Clear, professional voice with British accent - perfect for Top Gear style
        
        # Use OpenAI TTS for high-quality voice generation
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.audio.speech.create(
            model="tts-1",
            voice=voice,
            input=req.text
        )
        
        # Get the audio data
        audio_bytes = BytesIO(response.content)
        audio_bytes.seek(0)
        
        print(f"🎤 Generated Top Gear TTS audio using voice: {voice}")
        return StreamingResponse(audio_bytes, media_type="audio/mpeg")
        
    except Exception as e:
        print(f"❌ OpenAI TTS generation failed: {e}")
        # Fallback to gTTS
        try:
            tts = gTTS(text=req.text, lang="en-gb")
            audio_bytes = BytesIO()
            tts.write_to_fp(audio_bytes)
            audio_bytes.seek(0)
            return StreamingResponse(audio_bytes, media_type="audio/mpeg")
        except:
            return {"error": "TTS generation failed"}

# Endpoint: Get car specs
@app.get("/get_specs")
def get_specs(car: str):
    try:
        print(f"🔍 Searching for comprehensive data for: {car}")
        
        # First, try the comprehensive multi-source approach (existing APIs)
        comprehensive_data = get_comprehensive_car_specs(car)
        
        if comprehensive_data:
            print(f"✅ Multi-source data found for: {car}")
            return comprehensive_data
        
        # If APIs fail, use AI to generate comprehensive data
        print(f"🤖 APIs failed, using AI to generate comprehensive data for: {car}")
        ai_comprehensive_data = generate_comprehensive_car_data_with_ai(car)
        
        if ai_comprehensive_data:
            print(f"✅ AI generated comprehensive data for: {car}")
            return ai_comprehensive_data
        
        # If comprehensive AI generation fails, try single car specs
        print(f"🤖 Comprehensive AI failed, trying single car specs for: {car}")
        ai_single_data = generate_single_car_specs_with_ai(car)
        
        if ai_single_data:
            print(f"✅ AI generated single car specs for: {car}")
            return ai_single_data
        
        # Final fallback - return basic structure with AI-generated data
        print(f"🤖 All methods failed, creating basic AI fallback for: {car}")
        parts = car.split()
        make = parts[0].upper() if len(parts) > 0 else "Unknown"
        model = " ".join(parts[1:]) if len(parts) > 1 else car
        
        # Try one more time with a simpler AI approach
        try:
            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a vehicle expert. Provide basic vehicle specifications in JSON format only."},
                    {"role": "user", "content": f"Provide basic specs for {car} in JSON format with make, model, year, engine_power_ps, engine_cylinders, top_speed_kph, zero_to_100_kph. Return ONLY JSON."}
                ],
                max_tokens=200,
                temperature=0.1
            )
            
            ai_response = response.choices[0].message.content.strip()
            try:
                fallback_data = json.loads(ai_response)
                fallback_data["data_source"] = "OpenAI Fallback"
                print(f"✅ Generated fallback data for: {car}")
                return fallback_data
            except:
                pass
        except:
            pass
        
        # Ultimate fallback
        print(f"❌ All methods failed for: {car}")
        return {
            "make": make,
            "model": model,
            "year": str(datetime.now().year),
            "trim_name": "Base",
            "engine_power_ps": "Unknown",
            "engine_cylinders": "Unknown",
            "top_speed_kph": "Unknown",
            "zero_to_100_kph": "Unknown",
            "engine_displacement": "Unknown",
            "fuel_type": "Unknown",
            "transmission": "Unknown",
            "drivetrain": "Unknown",
            "data_source": "No data available"
        }
        
    except Exception as e:
        print(f"❌ Error in get_specs: {e}")
        return {
            "make": "Unknown",
            "model": car,
            "year": "Unknown",
            "trim_name": "Base",
            "engine_power_ps": "Unknown",
            "engine_cylinders": "Unknown",
            "top_speed_kph": "Unknown",
            "zero_to_100_kph": "Unknown",
            "engine_displacement": "Unknown",
            "fuel_type": "Unknown",
            "transmission": "Unknown",
            "drivetrain": "Unknown",
            "data_source": "Error occurred"
        }

# Utility endpoints for cache management
@app.get("/cache/status")
def get_cache_status():
    """Get cache status and statistics"""
    try:
        cache_size = len(ai_cache)
        valid_entries = sum(1 for entry in ai_cache.values() if is_cache_valid(entry))
        expired_entries = cache_size - valid_entries
        
        return {
            "total_entries": cache_size,
            "valid_entries": valid_entries,
            "expired_entries": expired_entries,
            "cache_keys": list(ai_cache.keys())
        }
    except Exception as e:
        return {"error": str(e)}

@app.post("/cache/clear")
def clear_cache():
    """Clear all cached AI data"""
    try:
        global ai_cache
        cleared_count = len(ai_cache)
        ai_cache = {}
        return {"message": f"Cache cleared successfully", "cleared_entries": cleared_count}
    except Exception as e:
        return {"error": str(e)}

@app.get("/cache/cleanup")
def cleanup_expired_cache():
    """Remove expired cache entries"""
    try:
        global ai_cache
        initial_count = len(ai_cache)
        
        # Remove expired entries
        expired_keys = []
        for key, entry in ai_cache.items():
            if not is_cache_valid(entry):
                expired_keys.append(key)
        
        for key in expired_keys:
            del ai_cache[key]
        
        return {
            "message": "Cache cleanup completed",
            "removed_entries": len(expired_keys),
            "remaining_entries": len(ai_cache),
            "initial_count": initial_count
        }
    except Exception as e:
        return {"error": str(e)}

# Endpoint to test AI generation directly
@app.get("/test/ai_generation")
def test_ai_generation(car: str):
    """Test AI generation for a specific car"""
    try:
        print(f"🧪 Testing AI generation for: {car}")
        
        # Test comprehensive generation
        comprehensive_result = generate_comprehensive_car_data_with_ai(car)
        if comprehensive_result:
            return {
                "car": car,
                "comprehensive_generation": "Success",
                "result": comprehensive_result
            }
        
        # Test single car generation
        single_result = generate_single_car_specs_with_ai(car)
        if single_result:
            return {
                "car": car,
                "comprehensive_generation": "Failed",
                "single_generation": "Success",
                "result": single_result
            }
        
        return {
            "car": car,
            "comprehensive_generation": "Failed",
            "single_generation": "Failed",
            "result": None
        }
        
    except Exception as e:
        return {"error": str(e)}

# Endpoint to test TTS voice
@app.get("/test/tts_voice")
def test_tts_voice():
    """Test the single TTS voice"""
    try:
        test_text = "This is a test of the voice narration for car descriptions."
        
        # Use a single, consistent voice
        voice = "echo"  # Clear, professional voice with British accent - perfect for Top Gear style
        
        # Use OpenAI TTS for high-quality voice generation
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.audio.speech.create(
            model="tts-1",
            voice=voice,
            input=test_text
        )
        
        # Get the audio data
        audio_bytes = BytesIO(response.content)
        audio_bytes.seek(0)
        
        return {
            "test_text": test_text,
            "voice": voice,
            "status": "Success",
            "audio_size": len(audio_bytes.getvalue())
        }
        
    except Exception as e:
        return {"error": str(e)}

# Endpoint to test different TTS voices
@app.get("/test/tts_voices")
def test_tts_voices(voice: str = "echo"):
    """Test different TTS voices"""
    try:
        test_text = "The Ferrari SF90 is absolutely brilliant! With 986 horsepower and a 0-100 time of 2.5 seconds, this car is simply magnificent."
        
        # Validate voice option
        valid_voices = ["alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer", "verse"]
        if voice not in valid_voices:
            return {"error": f"Invalid voice. Choose from: {', '.join(valid_voices)}"}
        
        # Use OpenAI TTS for high-quality voice generation
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.audio.speech.create(
            model="tts-1",
            voice=voice,
            input=test_text
        )
        
        # Get the audio data
        audio_bytes = BytesIO(response.content)
        audio_bytes.seek(0)
        
        return {
            "test_text": test_text,
            "voice": voice,
            "status": "Success",
            "audio_size": len(audio_bytes.getvalue()),
            "available_voices": valid_voices
        }
        
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
