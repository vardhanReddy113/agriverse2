from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
import random

app = FastAPI(
    title="AgriVerse AI — Standalone Backend API",
    version="3.0.0",
    description="REST API backend for AgriVerse AI, ready for independent deployment on Render, Railway, or Fly.io."
)

# Allow all origins so separately hosted frontends (Vercel, Netlify, GitHub Pages) can connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- PYDANTIC SCHEMAS ---
class SoilInput(BaseModel):
    nitrogen: float
    phosphorus: float
    potassium: float
    ph: float
    acreage: float = 1.0

class ValveToggle(BaseModel):
    zone_id: int
    action: str  # "OPEN" or "CLOSE"

class ChatQuery(BaseModel):
    message: str
    language: str = "en"

class CropListing(BaseModel):
    crop_name: str
    variety: str
    quantity_quintals: float
    expected_price: float
    location: str

class OrderItem(BaseModel):
    item_name: str
    category: str
    price: float
    quantity: int = 1

# --- IN-MEMORY STATE ---
valve_states = {
    1: {"zone": "Paddy Basin", "status": "OPEN", "flow_lpm": 120, "moisture": "46%", "runtime": "22 mins remaining", "img": "https://images.unsplash.com/photo-1530507629858-e4977d30e9e0?w=600&auto=format&fit=crop&q=80"},
    2: {"zone": "Chilli Drip Line", "status": "PAUSED", "flow_lpm": 0, "moisture": "32%", "runtime": "Paused (Rain Forecast)", "img": "https://images.unsplash.com/photo-1592417817098-8f3d6910985b?w=600&auto=format&fit=crop&q=80"},
    3: {"zone": "Cotton Sprinkler", "status": "STANDBY", "flow_lpm": 0, "moisture": "38%", "runtime": "Scheduled 05:00 AM", "img": "https://images.unsplash.com/photo-1586771107445-d3ca888129ff?w=600&auto=format&fit=crop&q=80"},
}

mandi_data = [
    {"crop": "Red Chilli (Teja / Dry)", "market": "Guntur Yard", "min": 17200, "modal": 19800, "max": 21500, "trend": "+4.2% ▲"},
    {"crop": "Paddy (Sona Masoori)", "market": "Tenali Yard", "min": 2180, "modal": 2320, "max": 2410, "trend": "Stable ▬"},
    {"crop": "Cotton (Medium Staple)", "market": "Warangal Yard", "min": 6800, "modal": 7450, "max": 7800, "trend": "+1.8% ▲"},
    {"crop": "Yellow Maize", "market": "Khammam Yard", "min": 1950, "modal": 2090, "max": 2180, "trend": "-0.8% ▼"},
]

orders_log = []

# --- ENDPOINTS ---
@app.get("/")
def root():
    return {
        "service": "AgriVerse AI Backend API",
        "status": "online",
        "docs_url": "/docs"
    }

@app.get("/api/health")
def health_check():
    return {"status": "connected", "engine": "AgriVerse AI FastAPI v3.0"}

@app.get("/api/telemetry")
def get_live_telemetry():
    return {
        "soil_moisture_pct": round(random.uniform(41.8, 43.9), 1),
        "canopy_temp_c": round(random.uniform(28.9, 30.2), 1),
        "humidity_pct": 68,
        "crop_health_index": 94,
        "ndvi": 0.81,
    }

@app.post("/api/soil/analyze")
def analyze_soil(data: SoilInput):
    urea_per_acre = max(15, round((280 - data.nitrogen) * 0.45))
    dap_per_acre = max(10, round((45 - data.phosphorus) * 1.1))
    mop_per_acre = max(0, round((250 - data.potassium) * 0.25))

    if data.ph < 6.0:
        conditioner = f"Lime (CaCO3) {round((6.5 - data.ph) * 400 * data.acreage)} kg"
    elif data.ph > 7.8:
        conditioner = f"Gypsum {round((data.ph - 7.2) * 500 * data.acreage)} kg"
    else:
        conditioner = "Soil pH Balanced (No amendment)"

    return {
        "urea_kg": round(urea_per_acre * data.acreage, 1),
        "dap_kg": round(dap_per_acre * data.acreage, 1),
        "mop_kg": round(mop_per_acre * data.acreage, 1),
        "conditioner": conditioner,
    }

@app.post("/api/disease/predict")
async def predict_disease(sample_type: Optional[str] = "early_blight", file: Optional[UploadFile] = File(None)):
    diagnostics = {
        "early_blight": {
            "disease": "Early Blight (Alternaria solani)",
            "crop": "Affected Crop: Solanaceae family (Tomato / Potato / Chilli)",
            "confidence": "97.8% Confidence",
            "chemical": "Foliar spray with Mancozeb 75% WP @ 2.5g/L or Azoxystrobin 23% SC @ 1ml/L water during clear morning hours.",
            "organic": "Spray Neem Seed Kernel Extract (NSKE 5%) or Trichoderma viride culture. Remove lower affected foliage."
        },
        "rice_blast": {
            "disease": "Rice Blast (Magnaporthe oryzae)",
            "crop": "Affected Crop: Paddy / Rice",
            "confidence": "95.4% Confidence",
            "chemical": "Spray Tricyclazole 75% WP @ 0.6g/L or Isoprothiolane 40% EC @ 1.5ml/L water.",
            "organic": "Avoid excess Nitrogen fertilization. Apply Pseudomonas fluorescens powder @ 10g/L."
        },
        "leaf_curl": {
            "disease": "Chilli Leaf Curl Virus (Begomovirus)",
            "crop": "Affected Crop: Guntur Chilli",
            "confidence": "98.9% Confidence",
            "chemical": "Control vector whiteflies with Diafenthiuron 50% WP @ 1.25g/L or Acetamiprid 20% SP @ 0.2g/L.",
            "organic": "Install yellow & blue sticky traps (20 per acre) and spray 10,000 PPM Neem Oil."
        }
    }
    res = diagnostics.get(sample_type, diagnostics["early_blight"]).copy()
    if file:
        res["disease"] = f"Custom Leaf Scan ({file.filename}): Early Fungal / Nutrient Stress"
        res["confidence"] = "96.4% Confidence"
    return res

@app.get("/api/irrigation/zones")
def get_irrigation_zones():
    return valve_states

@app.post("/api/irrigation/toggle")
def toggle_irrigation_zone(payload: ValveToggle):
    if payload.zone_id not in valve_states:
        raise HTTPException(status_code=404, detail="Zone not found")
    action = payload.action.upper()
    if action == "OPEN":
        valve_states[payload.zone_id]["status"] = "OPEN"
        valve_states[payload.zone_id]["flow_lpm"] = 120
        valve_states[payload.zone_id]["runtime"] = "30 mins active cycle"
    else:
        valve_states[payload.zone_id]["status"] = "CLOSED"
        valve_states[payload.zone_id]["flow_lpm"] = 0
        valve_states[payload.zone_id]["runtime"] = "Manually stopped"
    return {"status": "updated", "zones": valve_states}

@app.get("/api/mandi/prices")
def get_mandi_prices():
    return {"rates": mandi_data}

@app.post("/api/mandi/sell")
def create_sell_listing(listing: CropListing):
    new_row = {
        "crop": f"{listing.crop_name} ({listing.variety}) [Direct Sale]",
        "market": f"{listing.location} ({listing.quantity_quintals} Q)",
        "min": int(listing.expected_price * 0.95),
        "modal": int(listing.expected_price),
        "max": int(listing.expected_price * 1.05),
        "trend": "LIVE LISTING"
    }
    mandi_data.insert(0, new_row)
    return {"status": "success", "rates": mandi_data}

@app.post("/api/inputs/order")
def place_input_order(order: OrderItem):
    orders_log.append(order.dict())
    return {"status": "confirmed", "message": f"Booked {order.item_name} (₹{order.price}). Total active orders: {len(orders_log)}"}

@app.post("/api/copilot/chat")
def copilot_chat(query: ChatQuery):
    text = query.message.lower()
    if "thrips" in text or "మిరప" in text:
        reply = "మిరపలో తామర పురుగుల (Thrips) నివారణకు ఎకరాకు 20 పసుపు/నీలి రంగు జిగురు అట్టలు పెట్టండి. తీవ్రత ఎక్కువగా ఉంటే Diafenthiuron 50% WP @ 1.25 గ్రాములు లీటరు నీటికి కలిపి సాయంత్రం వేళ పిచికారీ చేయండి."
    elif "paddy" in text or "వరి" in text or "fertilizer" in text:
        reply = "వరి సాగులో 3 ఎకరాలకు: మొదటి దఫాగా 45 kg DAP మరియు 15 kg పొటాష్ ఆఖరి దుక్కిలో వేయాలి. నాటిన 20-25 రోజులకు 40 kg యూరియా + జింక్ వేయడం మంచిది."
    elif "subsidy" in text or "apmip" in text:
        reply = "APMIP పథకం కింద చిన్న/సన్నకారు రైతులకు డ్రిప్ మరియు స్ప్రింక్లర్లపై 90% వరకు రాయితీ లభిస్తుంది. మీ గ్రామ రైతు భరోసా కేంద్రం (RBK) వద్ద పట్టాదారు పాస్ బుక్ మరియు ఆధార్ కార్డుతో నమోదు చేసుకోండి."
    else:
        reply = "AgriVerse AI Live Telemetry Check: Your plot soil moisture (42.8%) and NDVI (0.81) are healthy. Avoid pesticide spraying tomorrow due to 12mm expected rainfall."
    return {"reply": reply}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)